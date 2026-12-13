"""
Upsert de ingesta → Supabase (esquema homes).

Los scrapers llaman a estas funciones al terminar (o fila a fila en boletines).
Requiere SUPABASE_DB_URL o DATABASE_URL.

Uso:
  from ingest import IngestSession, available

  with IngestSession("municipio", municipio_slug="mostoles") as ses:
      ses.save_municipio({...})
      ses.save_proyectos([...])
      ses.save_licencias([...])
      ses.save_documentos([...])
"""

from __future__ import annotations

import json
import logging
import os
import sys
import threading
import time
from collections import Counter
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterator, Literal

import psycopg2
from psycopg2.extras import Json, execute_values

POC_ROOT = Path(__file__).resolve().parents[1]
DB_DIR = Path(__file__).resolve().parent
if str(POC_ROOT) not in sys.path:
    sys.path.insert(0, str(POC_ROOT))
if str(DB_DIR) not in sys.path:
    sys.path.insert(0, str(DB_DIR))

from license_territory import resolve_territory, territorial_raw

from municipio.geometry import geometry_bbox, record_geometry  # noqa: E402
from municipio.entity_policy import annotate  # noqa: E402
from entity_reprocess import classify_written, classify_written_projects, ensure_schema, reprocess_queue  # noqa: E402
from license_dates import license_temporal  # noqa: E402
from project_semantics import apply as apply_project_semantics, source_record  # noqa: E402
from municipio.geography_control import normalize_record, manifest_geography_config, valid_coordinates  # noqa: E402

SCHEMA = "homes"
LICENSE_LOOKUP_BATCH_SIZE = 500

_GEOM_TYPES = {
    "Polygon",
    "MultiPolygon",
    "LineString",
    "MultiLineString",
    "Point",
    "MultiPoint",
}


def _load_dotenv() -> None:
    path = POC_ROOT / ".env"
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        if not key or key in os.environ:
            continue
        val = val.strip().strip("'").strip('"')
        os.environ[key] = val


def available() -> bool:
    _load_dotenv()
    return bool(os.environ.get("SUPABASE_DB_URL") or os.environ.get("DATABASE_URL"))


def pg_url() -> str:
    _load_dotenv()
    url = os.environ.get("SUPABASE_DB_URL") or os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("Falta SUPABASE_DB_URL o DATABASE_URL")
    return url


# TCP keepalives so a connection the pooler dropped fails in ~2 min instead of
# blocking recv() forever (refresh-web-data 2026-12-07 hung 48 min this way).
_CONNECT_KWARGS = {
    "connect_timeout": 15,
    "keepalives": 1,
    "keepalives_idle": 30,
    "keepalives_interval": 10,
    "keepalives_count": 6,
    "tcp_user_timeout": 120000,
}


def connect():
    return psycopg2.connect(pg_url(), **_CONNECT_KWARGS)


def _now() -> datetime:
    return datetime.now(UTC)


def _blank(s: Any) -> str | None:
    t = str(s or "").strip()
    return t or None


def _float(v: Any) -> float | None:
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _int(v: Any) -> int | None:
    if v is None or v == "":
        return None
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def _bool(v: Any) -> bool | None:
    if v is None or v == "":
        return None
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() in ("1", "true", "yes", "sí", "si")


def _jsonish(v: Any, *, default: Any = None) -> Any:
    if v is None:
        v = default
    if v is None:
        return None
    if isinstance(v, Json):
        return v
    if isinstance(v, (dict, list)):
        return Json(v)
    return v


def _latlng(rec: dict[str, Any]) -> tuple[float | None, float | None]:
    lat = _float(rec.get("lat"))
    lng = rec.get("lon") if rec.get("lon") is not None else rec.get("lng")
    lng = _float(lng)
    if not valid_coordinates(lat, lng) or not (27 <= lat <= 44 and -19 <= lng <= 5):
        return None, None
    return lat, lng


def _iso_date(value: Any) -> str | None:
    """YYYY-MM-DD real, o None si el texto no es una fecha de calendario.

    Portales a veces meten un número de documento (2020_13-896) en el campo
    fecha y acaba como 2020-13-01, que Postgres rechaza y aborta el sync entero.
    """
    text = _blank(value)
    if not text:
        return None
    head = text[:10]
    try:
        datetime.strptime(head, "%Y-%m-%d")
    except ValueError:
        return None
    return head


@contextmanager
def _owned_conn(conn) -> Iterator[Any]:
    if conn is not None:
        yield conn
        return
    with connect() as owned:
        yield owned
        owned.commit()


def _next_licencia_ids(cur, keys: list[str]) -> dict[str, int]:
    if not keys:
        return {}
    # The snapshot reconciliation uses the same lock before allocating IDs.
    cur.execute(f"LOCK TABLE {SCHEMA}.licencia IN SHARE ROW EXCLUSIVE MODE")
    unique_keys = list(dict.fromkeys(keys))
    out = {}
    for start in range(0, len(unique_keys), LICENSE_LOOKUP_BATCH_SIZE):
        cur.execute(
            f"SELECT licencia_key, id FROM {SCHEMA}.licencia WHERE licencia_key = ANY(%s)",
            (unique_keys[start:start + LICENSE_LOOKUP_BATCH_SIZE],),
        )
        out.update((str(key), int(license_id)) for key, license_id in cur.fetchall())
    cur.execute(f"SELECT COALESCE(MAX(id), 0) FROM {SCHEMA}.licencia")
    nxt = int(cur.fetchone()[0]) + 1
    for k in keys:
        if k not in out:
            out[k] = nxt
            nxt += 1
    return out


# ---------------------------------------------------------------------------
# Municipio
# ---------------------------------------------------------------------------

def save_municipio(row: dict[str, Any], *, conn=None) -> str:
    slug = str(row["slug"]).strip()
    if not slug:
        raise ValueError("municipio.slug vacío")
    now = _now()
    with _owned_conn(conn) as c, c.cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO {SCHEMA}.municipio (
              slug, nombre, provincia, comunidad_autonoma, ine, lat, lng,
              portal_url, adapter, last_ingest_at, raw, inserted_at, updated_at
            ) VALUES (
              %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
            ON CONFLICT (slug) DO UPDATE SET
              nombre = EXCLUDED.nombre,
              provincia = COALESCE(EXCLUDED.provincia, {SCHEMA}.municipio.provincia),
              comunidad_autonoma = COALESCE(EXCLUDED.comunidad_autonoma, {SCHEMA}.municipio.comunidad_autonoma),
              ine = COALESCE(EXCLUDED.ine, {SCHEMA}.municipio.ine),
              lat = COALESCE(EXCLUDED.lat, {SCHEMA}.municipio.lat),
              lng = COALESCE(EXCLUDED.lng, {SCHEMA}.municipio.lng),
              portal_url = COALESCE(EXCLUDED.portal_url, {SCHEMA}.municipio.portal_url),
              adapter = COALESCE(EXCLUDED.adapter, {SCHEMA}.municipio.adapter),
              last_ingest_at = COALESCE(EXCLUDED.last_ingest_at, {SCHEMA}.municipio.last_ingest_at),
              raw = EXCLUDED.raw,
              updated_at = EXCLUDED.updated_at
            """,
            (
                slug,
                str(row.get("nombre") or slug),
                _blank(row.get("provincia")),
                _blank(row.get("comunidad_autonoma")),
                _blank(row.get("ine")),
                _float(row.get("lat")),
                _float(row.get("lng")),
                _blank(row.get("portal_url")),
                _blank(row.get("adapter")),
                row.get("last_ingest_at"),
                Json(row.get("raw") if isinstance(row.get("raw"), dict) else {}),
                now,
                now,
            ),
        )
    return slug


def clear_last_ingest_at(slug: str, *, conn=None) -> None:
    """Quita la marca de ingest. No vuelve a encolar: un fallo va a la dead letter."""
    with _owned_conn(conn) as c, c.cursor() as cur:
        cur.execute(
            f"UPDATE {SCHEMA}.municipio SET last_ingest_at = NULL, updated_at = %s WHERE slug = %s",
            (_now(), slug),
        )


def _ensure_dead_letter(cur) -> None:
    cur.execute((DB_DIR / "schema_refresh_dead_letter.sql").read_text(encoding="utf-8"))


def park_dead_letter(slug: str, *, step: str, error: str, conn=None) -> None:
    """Aparta el municipio. El cron deja de elegirlo."""
    slug = str(slug or "").strip()
    if not slug:
        return
    with _owned_conn(conn) as c, c.cursor() as cur:
        _ensure_dead_letter(cur)
        cur.execute(
            f"""INSERT INTO {SCHEMA}.municipio_dead_letter (slug, failed_step, error)
                VALUES (%s, %s, %s)
                ON CONFLICT (slug) DO UPDATE
                  SET failed_step = EXCLUDED.failed_step,
                      error = EXCLUDED.error,
                      created_at = now()""",
            (slug, step, error[:4000]),
        )


def fetch_dead_letter_slugs(*, conn=None, strict: bool = False) -> set[str]:
    """Slugs aparcados. Con ``strict`` el error se propaga en vez de devolver vacío."""
    if not available():
        return set()
    try:
        with _owned_conn(conn) as c, c.cursor() as cur:
            _ensure_dead_letter(cur)
            cur.execute(f"SELECT slug FROM {SCHEMA}.municipio_dead_letter")
            return {row[0] for row in cur.fetchall()}
    except Exception as exc:
        if strict:
            raise
        print(f"aviso schedule: no se pudo leer la dead letter ({exc})", flush=True)
        return set()


def release_dead_letter(slug: str, *, conn=None) -> None:
    slug = str(slug or "").strip()
    if not slug or not available():
        return
    with _owned_conn(conn) as c, c.cursor() as cur:
        _ensure_dead_letter(cur)
        cur.execute(f"DELETE FROM {SCHEMA}.municipio_dead_letter WHERE slug = %s", (slug,))


def touch_last_ingest_at(slug: str, *, conn=None) -> None:
    """Marca el municipio como refrescado ahora (solo tras ingest OK)."""
    slug = str(slug or "").strip()
    if not slug:
        return
    now = _now()
    with _owned_conn(conn) as c, c.cursor() as cur:
        cur.execute(
            f"""
            UPDATE {SCHEMA}.municipio
            SET last_ingest_at = %s, updated_at = %s
            WHERE slug = %s
            """,
            (now, now, slug),
        )


def fetch_last_ingest_at(*, conn=None) -> dict[str, datetime]:
    """slug → última ingest OK (UTC)."""
    if not available() and conn is None:
        return {}
    with _owned_conn(conn) as c, c.cursor() as cur:
        cur.execute(
            f"SELECT slug, last_ingest_at FROM {SCHEMA}.municipio WHERE last_ingest_at IS NOT NULL"
        )
        out: dict[str, datetime] = {}
        for slug, ts in cur.fetchall():
            if slug and ts:
                if getattr(ts, "tzinfo", None) is None:
                    ts = ts.replace(tzinfo=UTC)
                out[str(slug)] = ts
        return out


def fetch_municipio_scraper_stats(*, conn=None) -> dict[str, dict[str, Any]]:
    """Agregados live por municipio (proyectos/licencias + relleno de campos)."""
    if not available() and conn is None:
        return {}
    try:
        with _owned_conn(conn) as c, c.cursor() as cur:
            cur.execute(
                f"""
                SELECT
                  municipio_slug,
                  COUNT(*)::int AS n,
                  COUNT(*) FILTER (WHERE fecha_aprob IS NOT NULL)::int AS with_fecha,
                  COUNT(*) FILTER (WHERE NULLIF(TRIM(COALESCE(enlace, '')), '') IS NOT NULL)::int AS with_url,
                  COUNT(*) FILTER (WHERE lat IS NOT NULL AND lng IS NOT NULL)::int AS with_coords,
                  COUNT(*) FILTER (WHERE has_geometry IS TRUE)::int AS with_geometry,
                  COUNT(*) FILTER (
                    WHERE NULLIF(TRIM(COALESCE(bocm_pdf_url, '')), '') IS NOT NULL
                       OR (
                            jsonb_typeof(COALESCE(documentacion_urls, '[]'::jsonb)) = 'array'
                            AND jsonb_array_length(documentacion_urls) > 0
                          )
                  )::int AS with_pdf,
                  COUNT(*) FILTER (
                    WHERE NULLIF(TRIM(COALESCE(expediente_grupo, '')), '') IS NOT NULL
                       OR NULLIF(TRIM(COALESCE(exp_numero_original, '')), '') IS NOT NULL
                       OR NULLIF(TRIM(COALESCE(raw_features_json->>'expte', '')), '') IS NOT NULL
                       OR NULLIF(TRIM(COALESCE(raw_features_json->>'expediente', '')), '') IS NOT NULL
                  )::int AS with_expediente,
                  COUNT(*) FILTER (
                    WHERE NULLIF(TRIM(COALESCE(tipo_legal, tipo_figura, tipo_obra, '')), '') IS NOT NULL
                  )::int AS with_tipo,
                  COUNT(*) FILTER (
                    WHERE NULLIF(TRIM(COALESCE(resumen_contenido, '')), '') IS NOT NULL
                      AND resumen_contenido IS DISTINCT FROM denominacion
                  )::int AS with_resumen,
                  COUNT(*) FILTER (
                    WHERE num_viviendas_max IS NOT NULL OR sup_total_m2 IS NOT NULL
                  )::int AS with_metrics,
                  COUNT(*) FILTER (
                    WHERE visor_fetched_at IS NOT NULL
                       OR COALESCE(nti_documentos_total, 0) > 0
                       OR (
                            jsonb_typeof(COALESCE(tramitacion, '[]'::jsonb)) = 'array'
                            AND jsonb_array_length(tramitacion) > 0
                          )
                  )::int AS with_visor
                FROM {SCHEMA}.proyecto_actividad
                WHERE NULLIF(TRIM(COALESCE(municipio_slug, '')), '') IS NOT NULL
                GROUP BY municipio_slug
                """
            )
            proyectos = {str(row[0]): row for row in cur.fetchall() if row[0]}
            cur.execute(
                f"""
                SELECT municipio_slug, COUNT(*)::int
                FROM {SCHEMA}.licencia_actividad
                WHERE NULLIF(TRIM(COALESCE(municipio_slug, '')), '') IS NOT NULL
                GROUP BY municipio_slug
                """
            )
            licencias = {str(slug): int(n) for slug, n in cur.fetchall() if slug}
    except Exception:
        return {}

    ingest = fetch_last_ingest_at(conn=conn)
    slugs = set(proyectos) | set(licencias) | set(ingest)
    out: dict[str, dict[str, Any]] = {}
    for slug in slugs:
        row = proyectos.get(slug)
        n = int(row[1]) if row else 0

        def _rate(idx: int) -> float:
            if not row or n <= 0:
                return 0.0
            return round(int(row[idx]) / n, 4)

        ts = ingest.get(slug)
        out[slug] = {
            "last_ingest_at": ts.isoformat() if ts else None,
            "proyectos": n,
            "licencias": int(licencias.get(slug) or 0),
            "fill": {
                "titulo": 1.0 if n else 0.0,
                "fecha": _rate(2),
                "url": _rate(3),
                "coords": _rate(4),
                "geometry": _rate(5),
                "pdf": _rate(6),
                "expediente": _rate(7),
                "tipo": _rate(8),
                "resumen": _rate(9),
                "metrics": _rate(10),
                "visor": _rate(11),
            },
            "with_coords": int(row[4]) if row else 0,
            "with_geometry": int(row[5]) if row else 0,
            "with_pdf": int(row[6]) if row else 0,
            "with_expediente": int(row[7]) if row else 0,
            "source": "db",
        }
    return out


def save_municipio_from_manifest(manifest: Any, *, conn=None) -> str:
    portal = getattr(manifest, "portal", None)
    return save_municipio(
        {
            "slug": manifest.slug,
            "nombre": manifest.nombre,
            "provincia": getattr(manifest, "provincia", None),
            "comunidad_autonoma": getattr(manifest, "comunidad_autonoma", None),
            "portal_url": getattr(portal, "base_url", None) if portal else None,
            "adapter": getattr(portal, "adapter", None) if portal else None,
            "raw": {"path": str(getattr(manifest, "path", "") or "")},
        },
        conn=conn,
    )


# ---------------------------------------------------------------------------
# Proyecto
# ---------------------------------------------------------------------------

_PROYECTO_UPSERT_COLS = [
    "id",
    "expediente_grupo",
    "exp_numero_original",
    "denominacion",
    "fecha_aprob",
    "enlace",
    "catalog_source",
    "sigma_layer_kind",
    "infopublica_inicio",
    "infopublica_fin",
    "figura_codigo",
    "tipo_figura",
    "organo_tramitador",
    "object_id",
    "sigma_synced_at",
    "has_geometry",
    "geom_geojson",
    "bbox_min_lng",
    "bbox_min_lat",
    "bbox_max_lng",
    "bbox_max_lat",
    "centroid_lat",
    "centroid_lng",
    "area_approx_m2",
    "raw_features_json",
    "sin_datos_visor",
    "visor_url",
    "visor_cabecera",
    "visor_ficha",
    "tramitacion",
    "documentacion_urls",
    "nti_documentos_total",
    "nti_documentos_muestra",
    "nti_listado_url",
    "visor_fetched_at",
    "visor_raw_json",
    "resumen_contenido",
    "tipo_legal",
    "escala",
    "contenido_principal",
    "fase",
    "fase_normalizada",
    "categoria_proyecto",
    "tipo_obra",
    "clasificacion_confianza",
    "clasificacion_fuentes",
    "bocm_primary_id",
    "bocm_source_id",
    "bocm_pub_date",
    "bocm_art_num",
    "bocm_title",
    "bocm_pdf_url",
    "bocm_municipio",
    "bocm_tipo_instrumento",
    "bocm_resumen",
    "bocm_es_relevante",
    "bocm_sigma_match_type",
    "bocm_sigma_match_score",
    "municipio",
    "municipio_slug",
    "fuente",
    "id_origen",
    "lat",
    "lng",
    "coord_source",
    "sector_key",
    "num_viviendas_max",
    "sup_total_m2",
    "sup_edificable_m2",
    "inserted_at",
    "updated_at",
]


def _checked_geography(rec: dict[str, Any], *, slug: str = "", nombre: str = "") -> dict[str, Any]:
    cfg = {}
    if slug:
        try:
            from municipio.manifest import load_manifest
            manifest = load_manifest(slug)
            cfg = manifest_geography_config(manifest)
            nombre = nombre or manifest.nombre
        except (FileNotFoundError, ValueError):
            pass
    return normalize_record(rec, cfg=cfg, municipality=nombre or str(rec.get("municipio") or ""), fetch_boundary=True)


def _checked_project_row(rec: dict[str, Any]) -> dict[str, Any]:
    # Direct writers bypass portal_proyecto_row. Replay source evidence here too.
    raw = rec.get("raw_features_json")
    if isinstance(raw, Json):
        raw = raw.adapted
    source = raw if isinstance(raw, dict) else rec
    checked = _checked_geography(source, slug=str(rec.get("municipio_slug") or ""), nombre=str(rec.get("municipio") or ""))
    out = dict(rec)
    for key in ("lat", "lng", "centroid_lat", "centroid_lng", "bbox_min_lng", "bbox_min_lat", "bbox_max_lng", "bbox_max_lat", "coord_source"):
        out[key] = checked.get(key)
    out["geom_geojson"] = Json(checked["geom_geojson"]) if checked.get("geom_geojson") else None
    out["has_geometry"] = bool(checked.get("geom_geojson"))
    out["raw_features_json"] = Json(checked)
    return out


def portal_proyecto_row(rec: dict[str, Any], *, slug: str, nombre: str) -> dict[str, Any] | None:
    rec = _checked_geography(rec, slug=slug, nombre=nombre)
    pid = _blank(rec.get("id"))
    if not pid:
        return None
    now = _now()
    titulo = str(rec.get("titulo") or rec.get("denominacion") or "").strip()
    tipo = str(rec.get("tipo") or rec.get("tipo_figura") or rec.get("figura_codigo") or "").strip()
    lat, lng = _latlng(rec)
    url = _blank(rec.get("url") or rec.get("enlace") or rec.get("visor_url"))
    docs: list[str] = []
    if rec.get("pdf_url"):
        docs.append(str(rec["pdf_url"]))
    if isinstance(rec.get("pdf_urls"), list):
        docs.extend(str(u) for u in rec["pdf_urls"][:40])
    if isinstance(rec.get("documentacion_urls"), list):
        docs.extend(str(u) for u in rec["documentacion_urls"][:40])
    docs = list(dict.fromkeys(d for d in docs if d))
    geom = record_geometry(rec)
    bbox = geometry_bbox(geom) if geom else None
    has_geom = bool(geom and str(geom.get("type") or "") in _GEOM_TYPES)
    fuente_raw = str(rec.get("fuente") or rec.get("source") or "ayuntamiento").strip().lower()
    if fuente_raw in ("sigma", "madrid-sigma"):
        fuente = "sigma"
    elif fuente_raw in ("bocm", "bocm_legacy"):
        fuente = "bocm"
    else:
        fuente = fuente_raw or "ayuntamiento"
    catalog_source = _blank(rec.get("catalog_source")) or (
        "sigma" if fuente == "sigma" else "ayuntamiento-portal"
    )
    visor_url = _blank(rec.get("visor_url")) or url
    nti_muestra = rec.get("nti_documentos_muestra")
    if not isinstance(nti_muestra, list):
        nti_muestra = docs[:5]
    tramitacion = rec.get("tramitacion") if isinstance(rec.get("tramitacion"), list) else []
    doc_urls = rec.get("documentacion_urls") if isinstance(rec.get("documentacion_urls"), list) else docs
    row = {
        "id": pid,
        "expediente_grupo": _blank(rec.get("expediente_grupo")),
        "exp_numero_original": _blank(rec.get("exp_numero_original")),
        "denominacion": _blank(titulo),
        "fecha_aprob": None,
        "enlace": url,
        "catalog_source": catalog_source,
        "sigma_layer_kind": _blank(rec.get("sigma_layer_kind")),
        "infopublica_inicio": _iso_date(rec.get("infopublica_inicio")),
        "infopublica_fin": _iso_date(rec.get("infopublica_fin")),
        "figura_codigo": _blank(rec.get("figura_codigo")),
        "tipo_figura": _blank(rec.get("tipo_figura")),
        "organo_tramitador": _blank(rec.get("organo_tramitador")),
        "object_id": _int(rec.get("object_id")),
        "sigma_synced_at": rec.get("sigma_synced_at"),
        "has_geometry": has_geom,
        "geom_geojson": Json(geom) if geom else None,
        "bbox_min_lng": rec.get("bbox_min_lng") if rec.get("bbox_min_lng") is not None else (bbox[0] if bbox else None),
        "bbox_min_lat": rec.get("bbox_min_lat") if rec.get("bbox_min_lat") is not None else (bbox[1] if bbox else None),
        "bbox_max_lng": rec.get("bbox_max_lng") if rec.get("bbox_max_lng") is not None else (bbox[2] if bbox else None),
        "bbox_max_lat": rec.get("bbox_max_lat") if rec.get("bbox_max_lat") is not None else (bbox[3] if bbox else None),
        "centroid_lat": rec.get("centroid_lat") if rec.get("centroid_lat") is not None else lat,
        "centroid_lng": rec.get("centroid_lng") if rec.get("centroid_lng") is not None else lng,
        "area_approx_m2": _float(rec.get("area_approx_m2")),
        "raw_features_json": Json(annotate({k: v for k, v in rec.items() if k != "id"})),
        "sin_datos_visor": bool(rec.get("sin_datos_visor")) if rec.get("sin_datos_visor") is not None else False,
        "visor_url": visor_url,
        "visor_cabecera": _jsonish(rec.get("visor_cabecera")),
        "visor_ficha": _jsonish(rec.get("visor_ficha")),
        "tramitacion": _jsonish(tramitacion, default=[]),
        "documentacion_urls": _jsonish(doc_urls, default=[]),
        "nti_documentos_total": _int(rec.get("nti_documentos_total")) or (len(docs) if docs else None),
        "nti_documentos_muestra": _jsonish(nti_muestra, default=[]),
        "nti_listado_url": _blank(rec.get("nti_listado_url")) or url,
        "visor_fetched_at": rec.get("visor_fetched_at"),
        "visor_raw_json": _jsonish(rec.get("visor_raw") or rec.get("visor_raw_json"), default={}),
        "resumen_contenido": None,
        "tipo_legal": _blank(rec.get("tipo_legal")) or _blank(tipo),
        "escala": _blank(rec.get("escala")),
        "contenido_principal": _blank(rec.get("contenido_principal")),
        "fase": None,
        "fase_normalizada": _blank(rec.get("fase_normalizada")),
        "categoria_proyecto": _blank(rec.get("categoria_proyecto")),
        "tipo_obra": _blank(rec.get("tipo_obra")),
        "clasificacion_confianza": _blank(rec.get("clasificacion_confianza")),
        "clasificacion_fuentes": _jsonish(
            rec.get("clasificacion_fuentes"),
            default={"source": fuente, "slug": slug},
        ),
        "bocm_primary_id": _blank(rec.get("bocm_primary_id")),
        "bocm_source_id": _blank(rec.get("bocm_source_id")) or ("sigma" if fuente == "sigma" else "ayuntamiento-portal"),
        "bocm_pub_date": None,
        "bocm_art_num": _blank(rec.get("bocm_art_num")),
        "bocm_title": _blank(rec.get("bocm_title")) or _blank(titulo),
        "bocm_pdf_url": _blank(rec.get("bocm_pdf_url")) or (docs[0] if docs else None),
        "bocm_municipio": _blank(rec.get("bocm_municipio")) or nombre,
        "bocm_tipo_instrumento": _blank(rec.get("bocm_tipo_instrumento")) or _blank(tipo),
        "bocm_resumen": None,
        "bocm_es_relevante": (
            None if rec.get("bocm_es_relevante") is None else bool(_bool(rec.get("bocm_es_relevante")))
        ),
        "bocm_sigma_match_type": _blank(rec.get("bocm_sigma_match_type")),
        "bocm_sigma_match_score": _float(rec.get("bocm_sigma_match_score")),
        "municipio": nombre,
        "municipio_slug": slug,
        "fuente": fuente,
        "id_origen": _blank(rec.get("id_origen")) or pid,
        "lat": lat,
        "lng": lng,
        "coord_source": _blank(rec.get("coord_source"))
        or ("sigma_ambito" if fuente == "sigma" and lat is not None else None)
        or ("ayuntamiento-portal" if lat is not None else None),
        "sector_key": _blank(rec.get("sector_key")) or slug,
        "num_viviendas_max": _int(rec.get("num_viviendas_max")),
        "sup_total_m2": _float(rec.get("sup_total_m2")),
        "sup_edificable_m2": _float(rec.get("sup_edificable_m2")),
        "inserted_at": now,
        "updated_at": now,
        "_docs": docs,
        "_titulo": titulo,
        "_hijas": {
            "tramitacion": tramitacion,
            "nti_docs": nti_muestra if isinstance(rec.get("nti_documentos_muestra"), list) else [],
            "bocm_publicaciones": rec.get("bocm_publicaciones")
            if isinstance(rec.get("bocm_publicaciones"), list)
            else [],
            "documentacion_urls": doc_urls if isinstance(doc_urls, list) else [],
        },
    }


    original = annotate({k: v for k, v in rec.items() if k != "id"})
    derived = apply_project_semantics(original, row)
    row["raw_features_json"] = Json({**original, "_semantic_contract": derived})
    return row


def _semantic_identity(row: dict[str, Any]) -> tuple[str, str, str] | None:
    raw = row.get("raw_features_json")
    raw = raw.adapted if isinstance(raw, Json) else raw
    derived = raw.get("_semantic_contract") if isinstance(raw, dict) else None
    if not isinstance(derived, dict):
        return None
    try:
        return (derived["source_hash"], derived["contract_version"], derived["template_version"])
    except KeyError:
        return None


def _rows_to_write(cur, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """New projects and real changes. An identical served state is left untouched."""
    keyed = [(row, _semantic_identity(row)) for row in rows]
    tracked = [row["id"] for row, ident in keyed if ident is not None]
    if not tracked:
        return rows
    cur.execute(
        f"""SELECT id,
                   raw_features_json->'_semantic_contract'->>'source_hash',
                   raw_features_json->'_semantic_contract'->>'contract_version',
                   raw_features_json->'_semantic_contract'->>'template_version'
            FROM {SCHEMA}.proyecto
            WHERE id = ANY(%s)""",
        (tracked,),
    )
    current = {project_id: (source_hash, contract_version, template_version)
               for project_id, source_hash, contract_version, template_version in cur.fetchall()}
    return [row for row, ident in keyed if ident is None or current.get(row["id"]) != ident]


def _semantic_history_ready(cur) -> bool:
    cur.execute("""SELECT EXISTS (
        SELECT 1 FROM pg_class c JOIN pg_constraint p ON p.conrelid=c.oid
        JOIN pg_attribute a ON a.attrelid=c.oid AND p.conkey=ARRAY[a.attnum]
        WHERE c.oid=(SELECT to_regclass('homes.proyectos_historico')) AND c.relrowsecurity
          AND p.contype='p' AND a.attname='id' AND a.attidentity='a'
          AND (SELECT to_regclass('homes.proyectos_historico_proyecto_created_idx')) IS NOT NULL
    )""")
    return cur.fetchone()[0]


def _ensure_semantic_history(cur) -> None:
    if not _semantic_history_ready(cur):
        cur.execute("SELECT pg_advisory_xact_lock(85720261014)")
        if not _semantic_history_ready(cur):
            cur.execute((DB_DIR / "schema_project_semantics.sql").read_text(encoding="utf-8"))


def save_semantic_versions(cur, rows: list[dict[str, Any]], *, schema_ready: bool = False) -> None:
    """Append one history row per project being written. Caller already dropped unchanged rows."""
    versions = []
    for row in rows:
        raw = row.get("raw_features_json")
        raw = raw.adapted if isinstance(raw, Json) else raw
        derived = raw.get("_semantic_contract") if isinstance(raw, dict) else None
        if derived:
            versions.append((row["id"], derived["source_hash"], derived["contract_version"],
                             derived["template_version"], Json(source_record(raw)), Json(derived)))
    if versions:
        # Only bootstrap a new or legacy schema. The ALTER statements otherwise
        # take table locks on every municipality's ingest transaction.
        if not schema_ready:
            _ensure_semantic_history(cur)
        execute_values(cur, f"""INSERT INTO {SCHEMA}.proyectos_historico
                         (proyecto_id, source_hash, contract_version, template_version, source_record, derivation)
                         VALUES %s""", versions, page_size=100)


def _classify_saved(conn, table: str, ids: list[str]) -> None:
    # Las escrituras y la retirada de la cola forman una sola transacción.
    for start in range(0, len(ids), 500):
        batch = ids[start:start + 500]
        with conn.cursor() as cur:
            cur.execute("SAVEPOINT classify_written_batch")
            try:
                classify_written(conn, table, batch)
            except (psycopg2.InterfaceError, psycopg2.OperationalError):
                raise
            except Exception:
                # Isolate bad records using the regular queue's per-row handling.
                cur.execute("ROLLBACK TO SAVEPOINT classify_written_batch")
                result = reprocess_queue(conn, table=table, ids=batch)
                if result["failed"]:
                    print(f"entity_policy_error: {table}: {result}", flush=True)
            cur.execute("RELEASE SAVEPOINT classify_written_batch")



def save_proyectos(rows: list[dict[str, Any]], *, conn=None, semantic_history_prepared: bool = False) -> int:
    ready = [r for r in rows if r and r.get("id")]
    if not ready:
        return 0
    # Geographic validation preserves every raw marker before semantic derivation.
    ready = [_checked_project_row(r) for r in ready]
    # Also guard canonical callers that bypass portal_proyecto_row.
    for row in ready:
        if row.get("municipio_slug") and row.get("fuente") not in ("sigma", "bocm", "bocm_legacy"):
            raw = row.get("raw_features_json")
            raw = raw.adapted if isinstance(raw, Json) else raw
            if not isinstance(raw, dict):
                raise ValueError(f"{row['id']}: missing original municipal record for semantic contract")
            original = source_record(raw)
            derived = apply_project_semantics(original, row)
            row["raw_features_json"] = Json({**original, "_semantic_contract": derived})
    cols = [c for c in _PROYECTO_UPSERT_COLS]
    sql = f"""
        INSERT INTO {SCHEMA}.proyecto ({", ".join(cols)}) VALUES %s
        ON CONFLICT (id) DO UPDATE SET
          denominacion = EXCLUDED.denominacion,
          enlace = EXCLUDED.enlace,
          visor_url = COALESCE(EXCLUDED.visor_url, {SCHEMA}.proyecto.visor_url),
          visor_cabecera = COALESCE(EXCLUDED.visor_cabecera, {SCHEMA}.proyecto.visor_cabecera),
          visor_ficha = COALESCE(EXCLUDED.visor_ficha, {SCHEMA}.proyecto.visor_ficha),
          visor_fetched_at = COALESCE(EXCLUDED.visor_fetched_at, {SCHEMA}.proyecto.visor_fetched_at),
          visor_raw_json = CASE
            WHEN EXCLUDED.visor_raw_json IS NOT NULL AND EXCLUDED.visor_raw_json <> '{{}}'::jsonb
            THEN EXCLUDED.visor_raw_json
            ELSE COALESCE({SCHEMA}.proyecto.visor_raw_json, EXCLUDED.visor_raw_json)
          END,
          tramitacion = CASE
            WHEN EXCLUDED.tramitacion IS NOT NULL AND EXCLUDED.tramitacion <> '[]'::jsonb
            THEN EXCLUDED.tramitacion
            ELSE COALESCE({SCHEMA}.proyecto.tramitacion, EXCLUDED.tramitacion)
          END,
          resumen_contenido = EXCLUDED.resumen_contenido,
          tipo_legal = COALESCE(EXCLUDED.tipo_legal, {SCHEMA}.proyecto.tipo_legal),
          escala = COALESCE(EXCLUDED.escala, {SCHEMA}.proyecto.escala),
          contenido_principal = EXCLUDED.contenido_principal,
          fase = CASE WHEN EXCLUDED.raw_features_json ? '_semantic_contract'
            THEN EXCLUDED.fase ELSE COALESCE(EXCLUDED.fase, {SCHEMA}.proyecto.fase) END,
          fase_normalizada = CASE WHEN EXCLUDED.raw_features_json ? '_semantic_contract'
            THEN EXCLUDED.fase_normalizada ELSE COALESCE(EXCLUDED.fase_normalizada, {SCHEMA}.proyecto.fase_normalizada) END,
          categoria_proyecto = COALESCE(EXCLUDED.categoria_proyecto, {SCHEMA}.proyecto.categoria_proyecto),
          tipo_obra = COALESCE(EXCLUDED.tipo_obra, {SCHEMA}.proyecto.tipo_obra),
          clasificacion_confianza = COALESCE(EXCLUDED.clasificacion_confianza, {SCHEMA}.proyecto.clasificacion_confianza),
          documentacion_urls = CASE
            WHEN EXCLUDED.documentacion_urls IS NOT NULL AND EXCLUDED.documentacion_urls <> '[]'::jsonb
            THEN EXCLUDED.documentacion_urls
            ELSE COALESCE({SCHEMA}.proyecto.documentacion_urls, EXCLUDED.documentacion_urls)
          END,
          nti_listado_url = COALESCE(EXCLUDED.nti_listado_url, {SCHEMA}.proyecto.nti_listado_url),
          nti_documentos_total = COALESCE(EXCLUDED.nti_documentos_total, {SCHEMA}.proyecto.nti_documentos_total),
          nti_documentos_muestra = CASE
            WHEN EXCLUDED.nti_documentos_muestra IS NOT NULL AND EXCLUDED.nti_documentos_muestra <> '[]'::jsonb
            THEN EXCLUDED.nti_documentos_muestra
            ELSE COALESCE({SCHEMA}.proyecto.nti_documentos_muestra, EXCLUDED.nti_documentos_muestra)
          END,
          expediente_grupo = COALESCE(EXCLUDED.expediente_grupo, {SCHEMA}.proyecto.expediente_grupo),
          exp_numero_original = COALESCE(EXCLUDED.exp_numero_original, {SCHEMA}.proyecto.exp_numero_original),
          sigma_layer_kind = COALESCE(EXCLUDED.sigma_layer_kind, {SCHEMA}.proyecto.sigma_layer_kind),
          fecha_aprob = CASE WHEN EXCLUDED.raw_features_json ? '_semantic_contract'
            THEN EXCLUDED.fecha_aprob ELSE COALESCE(EXCLUDED.fecha_aprob, {SCHEMA}.proyecto.fecha_aprob) END,
          infopublica_inicio = COALESCE(EXCLUDED.infopublica_inicio, {SCHEMA}.proyecto.infopublica_inicio),
          infopublica_fin = COALESCE(EXCLUDED.infopublica_fin, {SCHEMA}.proyecto.infopublica_fin),
          figura_codigo = COALESCE(EXCLUDED.figura_codigo, {SCHEMA}.proyecto.figura_codigo),
          tipo_figura = COALESCE(EXCLUDED.tipo_figura, {SCHEMA}.proyecto.tipo_figura),
          organo_tramitador = COALESCE(EXCLUDED.organo_tramitador, {SCHEMA}.proyecto.organo_tramitador),
          object_id = COALESCE(EXCLUDED.object_id, {SCHEMA}.proyecto.object_id),
          sigma_synced_at = COALESCE(EXCLUDED.sigma_synced_at, {SCHEMA}.proyecto.sigma_synced_at),
          area_approx_m2 = COALESCE(EXCLUDED.area_approx_m2, {SCHEMA}.proyecto.area_approx_m2),
          sin_datos_visor = EXCLUDED.sin_datos_visor OR {SCHEMA}.proyecto.sin_datos_visor,
          municipio = EXCLUDED.municipio,
          municipio_slug = COALESCE(EXCLUDED.municipio_slug, {SCHEMA}.proyecto.municipio_slug),
          fuente = COALESCE(EXCLUDED.fuente, {SCHEMA}.proyecto.fuente),
          id_origen = COALESCE(EXCLUDED.id_origen, {SCHEMA}.proyecto.id_origen),
          bocm_primary_id = COALESCE(EXCLUDED.bocm_primary_id, {SCHEMA}.proyecto.bocm_primary_id),
          bocm_municipio = EXCLUDED.bocm_municipio,
          bocm_pub_date = CASE WHEN EXCLUDED.raw_features_json ? '_semantic_contract'
            THEN EXCLUDED.bocm_pub_date ELSE COALESCE(EXCLUDED.bocm_pub_date, {SCHEMA}.proyecto.bocm_pub_date) END,
          bocm_art_num = COALESCE(EXCLUDED.bocm_art_num, {SCHEMA}.proyecto.bocm_art_num),
          bocm_title = EXCLUDED.bocm_title,
          bocm_pdf_url = COALESCE(EXCLUDED.bocm_pdf_url, {SCHEMA}.proyecto.bocm_pdf_url),
          bocm_tipo_instrumento = EXCLUDED.bocm_tipo_instrumento,
          bocm_resumen = EXCLUDED.bocm_resumen,
          bocm_source_id = EXCLUDED.bocm_source_id,
          bocm_es_relevante = EXCLUDED.bocm_es_relevante,
          bocm_sigma_match_type = COALESCE(EXCLUDED.bocm_sigma_match_type, {SCHEMA}.proyecto.bocm_sigma_match_type),
          bocm_sigma_match_score = COALESCE(EXCLUDED.bocm_sigma_match_score, {SCHEMA}.proyecto.bocm_sigma_match_score),
          lat = EXCLUDED.lat,
          lng = EXCLUDED.lng,
          coord_source = EXCLUDED.coord_source,
          has_geometry = EXCLUDED.has_geometry,
          geom_geojson = EXCLUDED.geom_geojson,
          bbox_min_lng = EXCLUDED.bbox_min_lng,
          bbox_min_lat = EXCLUDED.bbox_min_lat,
          bbox_max_lng = EXCLUDED.bbox_max_lng,
          bbox_max_lat = EXCLUDED.bbox_max_lat,
          centroid_lat = EXCLUDED.centroid_lat,
          centroid_lng = EXCLUDED.centroid_lng,
          sector_key = EXCLUDED.sector_key,
          num_viviendas_max = COALESCE(EXCLUDED.num_viviendas_max, {SCHEMA}.proyecto.num_viviendas_max),
          sup_total_m2 = COALESCE(EXCLUDED.sup_total_m2, {SCHEMA}.proyecto.sup_total_m2),
          sup_edificable_m2 = COALESCE(EXCLUDED.sup_edificable_m2, {SCHEMA}.proyecto.sup_edificable_m2),
          raw_features_json = EXCLUDED.raw_features_json,
          clasificacion_fuentes = EXCLUDED.clasificacion_fuentes,
          catalog_source = EXCLUDED.catalog_source,
          updated_at = EXCLUDED.updated_at
    """
    with _owned_conn(conn) as c, c.cursor() as cur:
        ready = _rows_to_write(cur, ready)
        if not ready:
            return 0
        tuples = [tuple(r.get(c) for c in cols) for r in ready]
        ensure_schema(c)
        execute_values(cur, sql, tuples, page_size=100)
        save_semantic_versions(cur, ready, schema_ready=semantic_history_prepared)
        ids = [str(r["id"]) for r in ready]
        if all(row.get("municipio_slug") == "madrid" and row.get("fuente") == "sigma" for row in ready):
            classify_written_projects(c, ids)
        else:
            _classify_saved(c, "proyecto", ids)
    return len(ready)


# ---------------------------------------------------------------------------
# Licencia
# ---------------------------------------------------------------------------

def _license_rows_to_write(cur, rows: list[tuple]) -> list[tuple]:
    """Filter before INSERT: its BEFORE trigger would enqueue even a no-op conflict."""
    keys = list(dict.fromkeys(row[1] for row in rows))
    if len(keys) > LICENSE_LOOKUP_BATCH_SIZE:
        # Keep PostgreSQL's key order for row locks across pages.
        cur.execute("SELECT key FROM unnest(%s::text[]) AS requested(key) ORDER BY key", (keys,))
        keys = [key for (key,) in cur.fetchall()]
    current = {}
    for start in range(0, len(keys), LICENSE_LOOKUP_BATCH_SIZE):
        cur.execute(
            f"""SELECT licencia_key, anio_dataset, fecha_alta, fecha_concesion,
                       tipo_expediente, objeto, unidad, lat, lng,
                       raw_json - '_entity_policy' - '_semantic_contract',
                       inmueble_id, municipio_slug, fuente, id_origen
                FROM {SCHEMA}.licencia WHERE licencia_key = ANY(%s)
                ORDER BY licencia_key FOR UPDATE""",
            (keys[start:start + LICENSE_LOOKUP_BATCH_SIZE],),
        )
        current.update((row[0], tuple(row[1:])) for row in cur.fetchall())
    ready = []
    for row in rows:
        previous = current.get(row[1])
        raw = row[14].adapted
        raw = {key: value for key, value in raw.items()
               if key not in ("_entity_policy", "_semantic_contract")}
        candidate = [row[i] for i in (3, 4, 5, 7, 10, 11, 12, 13)]
        candidate += [raw, row[2], row[16], row[17], row[18]]
        # Match the upsert's COALESCE behavior for optional fields.
        if previous is not None:
            for index in (3, 4, 5, 9, 12):
                if candidate[index] is None:
                    candidate[index] = previous[index]
        if previous != tuple(candidate):
            ready.append(row)
    return ready


def save_licencias(rows: list[dict[str, Any]], *, conn=None) -> int:
    ready = [r for r in rows if r and (r.get("id") or r.get("licencia_key") or r.get("id_origen"))]
    if not ready:
        return 0
    keys = [str(r.get("id") or r.get("licencia_key") or r.get("id_origen")) for r in ready]
    now = _now()
    with _owned_conn(conn) as c, c.cursor() as cur:
        ensure_schema(c)
        id_map = _next_licencia_ids(cur, keys)
        tuples = []
        for rec, key in zip(ready, keys):
            rec = _checked_geography(rec, slug=str(rec.get("municipio_slug") or ""))
            lat, lng = _latlng(rec)
            temporal = license_temporal(rec, as_of=now.date())
            if temporal["quarantine"]:
                print(f"Temporal quarantine licencia={key}: " + ", ".join(f["field"] + ":" + f["reason"] for f in temporal["quarantine"]), file=sys.stderr)
            grant = temporal["fields"]["fecha_concesion"]
            alta = temporal["fields"]["fecha_alta"]
            fecha = grant["value"]
            anio = temporal["year"]

            territory = resolve_territory(rec)
            slug = territory["municipio_slug"]
            if territory["reason"]:
                logging.warning("license territory quarantine key=%s reason=%s", key, territory["reason"])
            tuples.append(
                (
                    id_map[key],
                    key,
                    rec.get("inmueble_id"),
                    anio,
                    alta["value"],
                    fecha,
                    _blank(rec.get("procedimiento")),
                    _blank(rec.get("tipo") or rec.get("tipo_expediente")),
                    _blank(rec.get("uso")),
                    _blank(rec.get("interesado")),
                    _blank(rec.get("titulo") or rec.get("objeto")),
                    _blank(rec.get("unidad") or rec.get("distrito")),
                    lat,
                    lng,
                    Json({**territorial_raw(rec), "temporal": temporal}),
                    rec.get("proyecto_id"),
                    slug,
                    rec.get("fuente") or rec.get("source"),
                    key,
                    now,
                    now,
                )
            )
        sql = f"""
            INSERT INTO {SCHEMA}.licencia (
              id, licencia_key, inmueble_id, anio_dataset, fecha_alta, fecha_concesion,
              procedimiento, tipo_expediente, uso, interesado, objeto, unidad,
              lat, lng, raw_json, proyecto_id, municipio_slug, fuente, id_origen,
              inserted_at, updated_at
            ) VALUES %s
            ON CONFLICT (licencia_key) DO UPDATE SET
              anio_dataset = EXCLUDED.anio_dataset,
              fecha_alta = EXCLUDED.fecha_alta,
              fecha_concesion = EXCLUDED.fecha_concesion,
              tipo_expediente = COALESCE(EXCLUDED.tipo_expediente, {SCHEMA}.licencia.tipo_expediente),
              objeto = COALESCE(EXCLUDED.objeto, {SCHEMA}.licencia.objeto),
              unidad = COALESCE(EXCLUDED.unidad, {SCHEMA}.licencia.unidad),
              lat = EXCLUDED.lat,
              lng = EXCLUDED.lng,
              raw_json = EXCLUDED.raw_json,
              inmueble_id = COALESCE(EXCLUDED.inmueble_id, {SCHEMA}.licencia.inmueble_id),
              municipio_slug = EXCLUDED.municipio_slug,
              fuente = EXCLUDED.fuente,
              id_origen = COALESCE(EXCLUDED.id_origen, {SCHEMA}.licencia.id_origen),
              updated_at = EXCLUDED.updated_at
            RETURNING id
        """
        tuples = _license_rows_to_write(cur, tuples)
        if not tuples:
            return 0
        # Clasificar únicamente las filas escritas, incluidas todas las páginas.
        written = execute_values(cur, sql, tuples, page_size=200, fetch=True)
        _classify_saved(c, "licencia", [str(row[0]) for row in written])
    return len(written)


def save_inmuebles(rows: list[dict[str, Any]], *, conn=None) -> dict[str, int]:
    """Upsert inmuebles por ndp_edificio. Devuelve ndp → id."""
    ready: list[dict[str, Any]] = []
    seen: set[str] = set()
    for rec in rows:
        ndp = _blank(rec.get("ndp_edificio"))
        if not ndp or ndp in seen:
            continue
        seen.add(ndp)
        ready.append(rec)
    if not ready:
        return {}
    now = _now()
    with _owned_conn(conn) as c, c.cursor() as cur:
        tuples = []
        for rec in ready:
            lat, lng = _latlng(rec)
            tuples.append(
                (
                    str(rec["ndp_edificio"]),
                    _blank(rec.get("direccion")),
                    _blank(rec.get("distrito")),
                    _blank(rec.get("barrio")),
                    lat,
                    lng,
                    _blank(rec.get("coord_source")),
                    now,
                    now,
                )
            )
        sql = f"""
            INSERT INTO {SCHEMA}.inmueble (
              ndp_edificio, direccion, distrito, barrio, lat, lng, coord_source,
              inserted_at, updated_at
            ) VALUES %s
            ON CONFLICT (ndp_edificio) DO UPDATE SET
              direccion = COALESCE(EXCLUDED.direccion, {SCHEMA}.inmueble.direccion),
              distrito = COALESCE(EXCLUDED.distrito, {SCHEMA}.inmueble.distrito),
              barrio = COALESCE(EXCLUDED.barrio, {SCHEMA}.inmueble.barrio),
              lat = COALESCE(EXCLUDED.lat, {SCHEMA}.inmueble.lat),
              lng = COALESCE(EXCLUDED.lng, {SCHEMA}.inmueble.lng),
              coord_source = COALESCE(EXCLUDED.coord_source, {SCHEMA}.inmueble.coord_source),
              updated_at = EXCLUDED.updated_at
        """
        execute_values(cur, sql, tuples, page_size=200)
        ndps = [str(r["ndp_edificio"]) for r in ready]
        cur.execute(
            f"SELECT ndp_edificio, id FROM {SCHEMA}.inmueble WHERE ndp_edificio = ANY(%s)",
            (ndps,),
        )
        return {str(r[0]): int(r[1]) for r in cur.fetchall()}


def save_proyecto_hijas(items: list[dict[str, Any]], *, conn=None) -> dict[str, int]:
    """Trámites visor, docs NTI y vínculos BOCM (particularidad Madrid)."""
    tramite_rows: list[tuple] = []
    docs_by_key: dict[tuple[str, str], tuple] = {}
    bocm_rows: list[tuple] = []
    now = _now()
    for item in items:
        pid = _blank(item.get("id"))
        hijas = item.get("_hijas") or {}
        if not pid:
            continue
        tram = hijas.get("tramitacion") or []
        if isinstance(tram, list):
            for i, t in enumerate(tram):
                if not isinstance(t, dict):
                    continue
                tramite_rows.append(
                    (
                        pid,
                        i,
                        _blank(t.get("fecha")),
                        _blank(t.get("tramite") or t.get("texto")),
                        _blank(t.get("organo")),
                        _blank(t.get("visorUrl") or t.get("visor_url")),
                        now,
                    )
                )
        nti_docs = hijas.get("nti_docs") or []
        if isinstance(nti_docs, list):
            for i, d in enumerate(nti_docs[:40]):
                if not isinstance(d, dict):
                    continue
                url = _blank(d.get("url"))
                if not url:
                    continue
                docs_by_key.setdefault(
                    (pid, url),
                    (
                        pid,
                        i,
                        url,
                        _blank(d.get("titulo")),
                        _blank(d.get("tooltip")),
                        _blank(d.get("rutaCarpetas")),
                        _blank(d.get("tipodocNti") or d.get("tipodoc_nti")),
                        _blank(d.get("fechaDocumento") or d.get("fecha_documento")),
                        "nti",
                    ),
                )
        for i, url in enumerate(hijas.get("documentacion_urls") or []):
            if not url:
                continue
            url = str(url)
            # The visor may repeat an NTI URL. Keep its richer NTI record.
            docs_by_key.setdefault((pid, url), (pid, 10000 + i, url, None, None, None, None, None, "visor"))
        for pub in hijas.get("bocm_publicaciones") or []:
            if not isinstance(pub, dict) or not pub.get("bocm_id"):
                continue
            bocm_rows.append(
                (
                    pid,
                    str(pub["bocm_id"]),
                    bool(pub.get("es_principal")),
                    _blank(pub.get("bocm_source_id")) or "bocm",
                    _blank(pub.get("pub_date") or pub.get("bocm_date")),
                    _blank(pub.get("art_num")),
                    _blank(pub.get("title")),
                    pub.get("es_relevante"),
                    _blank(pub.get("tipo_instrumento")),
                    _blank(pub.get("nombre_sector")),
                    _blank(pub.get("procedimiento_expediente")),
                    _blank(pub.get("resumen")),
                    _blank(pub.get("match_type")),
                    _float(pub.get("match_score")),
                    now,
                )
            )
    doc_rows = list(docs_by_key.values())
    stats = {"proyecto_tramite": 0, "proyecto_documento": 0, "proyecto_bocm_publicacion": 0}
    if not tramite_rows and not doc_rows and not bocm_rows:
        return stats
    pids = list({r[0] for r in tramite_rows + doc_rows + bocm_rows})
    with _owned_conn(conn) as c, c.cursor() as cur:
        cur.execute(
            f"DELETE FROM {SCHEMA}.proyecto_tramite WHERE proyecto_id = ANY(%s)",
            (pids,),
        )
        cur.execute(
            f"DELETE FROM {SCHEMA}.proyecto_documento WHERE proyecto_id = ANY(%s)",
            (pids,),
        )
        if tramite_rows:
            execute_values(
                cur,
                f"""
                INSERT INTO {SCHEMA}.proyecto_tramite (
                  proyecto_id, orden, fecha, tramite, organo, visor_url, fetched_at
                ) VALUES %s
                """,
                tramite_rows,
                page_size=500,
            )
            stats["proyecto_tramite"] = len(tramite_rows)
        if doc_rows:
            execute_values(
                cur,
                f"""
                INSERT INTO {SCHEMA}.proyecto_documento (
                  proyecto_id, orden, url, titulo, tooltip, ruta_carpetas,
                  tipodoc_nti, fecha_documento, fuente
                ) VALUES %s
                ON CONFLICT (proyecto_id, url) DO UPDATE SET
                  titulo = COALESCE(EXCLUDED.titulo, {SCHEMA}.proyecto_documento.titulo),
                  fuente = EXCLUDED.fuente
                """,
                doc_rows,
                page_size=500,
            )
            stats["proyecto_documento"] = len(doc_rows)
        if bocm_rows:
            execute_values(
                cur,
                f"""
                INSERT INTO {SCHEMA}.proyecto_bocm_publicacion (
                  proyecto_id, bocm_id, es_principal, bocm_source_id, pub_date,
                  art_num, title, es_relevante, tipo_instrumento, nombre_sector,
                  procedimiento_expediente, resumen, match_type, match_score, inserted_at
                ) VALUES %s
                ON CONFLICT (bocm_id) DO UPDATE SET
                  proyecto_id = EXCLUDED.proyecto_id,
                  es_principal = EXCLUDED.es_principal,
                  pub_date = COALESCE(EXCLUDED.pub_date, {SCHEMA}.proyecto_bocm_publicacion.pub_date),
                  match_type = COALESCE(EXCLUDED.match_type, {SCHEMA}.proyecto_bocm_publicacion.match_type)
                """,
                bocm_rows,
                page_size=500,
            )
            stats["proyecto_bocm_publicacion"] = len(bocm_rows)
    return stats


# ---------------------------------------------------------------------------
# Publicación (boletín)
# ---------------------------------------------------------------------------

def publicacion_id(*, boletin: str, fecha: str, art_num: str, fingerprint: str | None) -> str:
    fp = (fingerprint or "na").strip() or "na"
    return f"{boletin}:{fecha}:{art_num}:{fp}"[:200]


def publicacion_from_boletin_row(row: dict[str, Any], *, boletin: str) -> dict[str, Any]:
    fecha = str(row.get("bocm_date") or row.get("fecha") or "")[:10]
    art = str(row.get("art_num") or "")
    fp = _blank(row.get("proyecto_fingerprint"))
    return {
        "id": publicacion_id(boletin=boletin, fecha=fecha, art_num=art, fingerprint=fp),
        "boletin": boletin,
        "fecha": fecha or None,
        "art_num": art or None,
        "titulo": str(row.get("title") or row.get("titulo") or "")[:2000],
        "pdf_url": _blank(row.get("pdf_url")),
        "pdf_path": _blank(row.get("pdf_path")),
        "municipio_nombre": _blank(row.get("municipio")),
        "resumen": _blank(row.get("resumen")),
        "num_viviendas_max": _int(row.get("num_viviendas_max")),
        "fingerprint": fp,
        "proyecto_id": _blank(row.get("proyecto_id")),
        "es_relevante": row.get("es_relevante"),
        "raw": {k: v for k, v in row.items() if k not in {"id"}},
    }


def save_publicaciones(rows: list[dict[str, Any]], *, conn=None) -> int:
    ready = [r for r in rows if r and r.get("id")]
    if not ready:
        return 0
    now = _now()
    tuples = []
    for r in ready:
        es_rel = r.get("es_relevante")
        if isinstance(es_rel, str):
            es_rel = es_rel.strip().lower() in {"1", "true", "yes", "si", "sí"}
        tuples.append(
            (
                r["id"],
                str(r.get("boletin") or "desconocido"),
                r.get("fecha") or None,
                _blank(r.get("art_num")),
                str(r.get("titulo") or ""),
                _blank(r.get("pdf_url")),
                _blank(r.get("pdf_path")),
                _blank(r.get("municipio_slug")),
                _blank(r.get("municipio_nombre")),
                _blank(r.get("resumen")),
                _int(r.get("num_viviendas_max")),
                _blank(r.get("fingerprint")),
                _blank(r.get("proyecto_id")),
                es_rel if isinstance(es_rel, bool) else None,
                Json(r.get("raw") if isinstance(r.get("raw"), dict) else r),
                now,
                now,
            )
        )
    sql = f"""
        INSERT INTO {SCHEMA}.publicacion (
          id, boletin, fecha, art_num, titulo, pdf_url, pdf_path,
          municipio_slug, municipio_nombre, resumen, num_viviendas_max,
          fingerprint, proyecto_id, es_relevante, raw, inserted_at, updated_at
        ) VALUES %s
        ON CONFLICT (id) DO UPDATE SET
          titulo = EXCLUDED.titulo,
          pdf_url = COALESCE(EXCLUDED.pdf_url, {SCHEMA}.publicacion.pdf_url),
          municipio_slug = COALESCE(EXCLUDED.municipio_slug, {SCHEMA}.publicacion.municipio_slug),
          municipio_nombre = COALESCE(EXCLUDED.municipio_nombre, {SCHEMA}.publicacion.municipio_nombre),
          resumen = COALESCE(EXCLUDED.resumen, {SCHEMA}.publicacion.resumen),
          num_viviendas_max = COALESCE(EXCLUDED.num_viviendas_max, {SCHEMA}.publicacion.num_viviendas_max),
          fingerprint = COALESCE(EXCLUDED.fingerprint, {SCHEMA}.publicacion.fingerprint),
          proyecto_id = COALESCE(EXCLUDED.proyecto_id, {SCHEMA}.publicacion.proyecto_id),
          es_relevante = COALESCE(EXCLUDED.es_relevante, {SCHEMA}.publicacion.es_relevante),
          raw = EXCLUDED.raw,
          updated_at = EXCLUDED.updated_at
    """
    with _owned_conn(conn) as c, c.cursor() as cur:
        execute_values(cur, sql, tuples, page_size=200)
    return len(tuples)


# ---------------------------------------------------------------------------
# Documento
# ---------------------------------------------------------------------------

def save_documentos(rows: list[dict[str, Any]], *, conn=None) -> int:
    ready = [r for r in rows if r and r.get("url")]
    if not ready:
        return 0
    now = _now()
    seen: set[str] = set()
    tuples = []
    for r in ready:
        url = str(r["url"]).strip()
        if not url or url in seen:
            continue
        seen.add(url)
        tuples.append(
            (
                _blank(r.get("proyecto_id")),
                _blank(r.get("publicacion_id")),
                url,
                _blank(r.get("titulo")),
                str(r.get("fuente") or "portal"),
                Json(r.get("extraido") if isinstance(r.get("extraido"), dict) else {}),
                now,
                now,
            )
        )
    if not tuples:
        return 0
    sql = f"""
        INSERT INTO {SCHEMA}.documento (
          proyecto_id, publicacion_id, url, titulo, fuente, extraido,
          inserted_at, updated_at
        ) VALUES %s
        ON CONFLICT (url) DO UPDATE SET
          proyecto_id = COALESCE(EXCLUDED.proyecto_id, {SCHEMA}.documento.proyecto_id),
          publicacion_id = COALESCE(EXCLUDED.publicacion_id, {SCHEMA}.documento.publicacion_id),
          titulo = COALESCE(EXCLUDED.titulo, {SCHEMA}.documento.titulo),
          fuente = EXCLUDED.fuente,
          extraido = EXCLUDED.extraido,
          updated_at = EXCLUDED.updated_at
    """
    with _owned_conn(conn) as c, c.cursor() as cur:
        execute_values(cur, sql, tuples, page_size=200)
    return len(tuples)


# ---------------------------------------------------------------------------
# ingest_run
# ---------------------------------------------------------------------------

def start_ingest_run(scraper: str, municipio_slug: str | None = None, *, conn=None) -> int:
    slug = _blank(municipio_slug)
    with _owned_conn(conn) as c, c.cursor() as cur:
        if slug:
            cur.execute(
                f"""
                INSERT INTO {SCHEMA}.municipio (slug, nombre)
                VALUES (%s, %s)
                ON CONFLICT (slug) DO NOTHING
                """,
                (slug, slug),
            )
        cur.execute(
            f"""
            INSERT INTO {SCHEMA}.ingest_run (scraper, municipio_slug, status)
            VALUES (%s, %s, 'running')
            RETURNING id
            """,
            (scraper, slug),
        )
        return int(cur.fetchone()[0])


def finish_ingest_run(
    run_id: int,
    *,
    status: str = "ok",
    rows_upserted: dict[str, Any] | None = None,
    error: str | None = None,
    conn=None,
) -> None:
    with _owned_conn(conn) as c, c.cursor() as cur:
        cur.execute(
            f"""
            UPDATE {SCHEMA}.ingest_run
            SET finished_at = now(),
                status = %s,
                rows_upserted = %s,
                error = %s
            WHERE id = %s AND status = 'running'
            """,
            (status, Json(rows_upserted or {}), _blank(error), run_id),
        )


class IngestSession:
    """Una ejecución de scraper: abre conexión, registra ingest_run y hace upserts."""

    def __init__(self, scraper: str, municipio_slug: str | None = None, *, conn=None):
        self.scraper = scraper
        self.municipio_slug = municipio_slug
        self.conn = conn
        self._external_conn = conn is not None
        self.run_id: int | None = None
        self.counts: dict[str, int] = {}

    def __enter__(self) -> "IngestSession":
        if not self._external_conn:
            self.conn = connect()
        try:
            self.run_id = start_ingest_run(
                self.scraper, self.municipio_slug, conn=self.conn
            )
            if not self._external_conn:
                self.conn.commit()
        except Exception:
            if not self._external_conn:
                self.conn.close()
            raise
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._external_conn:
            # The caller owns the atomic fenced publication transaction. Never
            # commit, roll back, close or suppress its exception in this scope.
            if exc is None:
                finish_ingest_run(self.run_id, status="ok",
                                  rows_upserted=self.counts, conn=self.conn)
            return
        try:
            if exc is not None and self.conn is not None:
                # Si no, el siguiente SQL ve la transacción abortada y tapa el error real.
                self.conn.rollback()
            if self.run_id is not None and self.conn is not None:
                finish_ingest_run(
                    self.run_id,
                    status="error" if exc else "ok",
                    rows_upserted=self.counts if exc is None else {},
                    error=str(exc) if exc else None,
                    conn=self.conn,
                )
                self.conn.commit()
            elif self.conn is not None:
                self.conn.commit()
        except Exception as failure:
            try:
                if self.conn is not None and not self.conn.closed:
                    self.conn.rollback()
                if self.run_id is not None:
                    finish_ingest_run(self.run_id, status="error",
                                      error=str(exc if exc is not None else failure))
            except Exception as tracking_error:
                logging.warning("No se pudo cerrar el registro de ingesta %s: %s", self.run_id, tracking_error)
            if exc is None:
                raise
        finally:
            if self.conn is not None:
                self.conn.close()
                self.conn = None

    def _bump(self, key: str, n: int) -> int:
        self.counts[key] = self.counts.get(key, 0) + n
        return n

    def save_municipio(self, row: dict[str, Any]) -> str:
        return save_municipio(row, conn=self.conn)

    def save_municipio_from_manifest(self, manifest: Any) -> str:
        return save_municipio_from_manifest(manifest, conn=self.conn)

    def save_proyectos(self, rows: list[dict[str, Any]]) -> int:
        return self._bump("proyecto", save_proyectos(rows, conn=self.conn))

    def save_licencias(self, rows: list[dict[str, Any]]) -> int:
        return self._bump("licencia", save_licencias(rows, conn=self.conn))

    def save_publicaciones(self, rows: list[dict[str, Any]]) -> int:
        return self._bump("publicacion", save_publicaciones(rows, conn=self.conn))

    def save_documentos(self, rows: list[dict[str, Any]]) -> int:
        return self._bump("documento", save_documentos(rows, conn=self.conn))

    def save_inmuebles(self, rows: list[dict[str, Any]]) -> dict[str, int]:
        ids = save_inmuebles(rows, conn=self.conn)
        self._bump("inmueble", len(ids))
        return ids

    def save_proyecto_hijas(self, rows: list[dict[str, Any]]) -> dict[str, int]:
        stats = save_proyecto_hijas(rows, conn=self.conn)
        for key, n in stats.items():
            self._bump(key, n)
        return stats

    def commit(self) -> None:
        if self._external_conn:
            raise RuntimeError("Transaction commit belongs to the fenced publisher")
        if self.conn is not None:
            self.conn.commit()


def optional_ingest_session(scraper: str, municipio_slug: str | None = None):
    """IngestSession si hay DB configurada; si no, context manager que devuelve None."""
    from contextlib import nullcontext

    if not available():
        return nullcontext(None)
    if os.getenv("SKIP_SUPABASE_INGEST", "").strip().lower() in ("1", "true", "yes"):
        return nullcontext(None)
    return IngestSession(scraper, municipio_slug)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def persist_boletin_row(session: IngestSession | None, row: dict[str, Any], *, boletin: str) -> None:
    """Guarda una fila de parseo de boletín. No lanza: el CSV es la fuente de verdad local."""
    if session is None:
        return
    try:
        pub = publicacion_from_boletin_row(row, boletin=boletin)
        session.save_publicaciones([pub])
        url = pub.get("pdf_url")
        if url:
            session.save_documentos(
                [
                    {
                        "publicacion_id": pub["id"],
                        "url": url,
                        "titulo": pub.get("titulo"),
                        "fuente": "boletin",
                    }
                ]
            )
        session.commit()
    except Exception as exc:
        print(f"  aviso supabase: {exc}", flush=True)


# Per-transaction limits for the Madrid publisher. 100 projects normally take
# 5-30 s; five minutes only trips when the database is stuck.
_MADRID_TX_LIMITS = "SET LOCAL statement_timeout = '5min'; SET LOCAL lock_timeout = '30s'"
_MADRID_TX_WATCHDOG_S = 6 * 60


def _cancel_quietly(conn) -> None:
    try:
        if not conn.closed:
            print("Madrid: sin respuesta del servidor, se cancela la consulta", flush=True)
            conn.cancel()
    except Exception as exc:  # The retry loop reports the failure itself.
        print(f"Madrid: no se pudo cancelar la consulta: {exc}", flush=True)


def _publish_madrid(manifest, projects, children, documents, licenses, *, projects_only: bool) -> dict[str, Any]:
    from contextlib import ExitStack, closing
    from db.madrid_license_snapshot import sync_snapshot

    counts: Counter[str] = Counter()
    scraper = "madrid-projects" if projects_only else "municipio"
    children_by_id = {row["id"]: row for row in children}
    batch_size = 100
    report = {}
    with ExitStack() as connections:
        conn = connections.enter_context(closing(connect()))

        def transaction(label, action):
            nonlocal conn
            for attempt in range(1, 4):
                # Last resort if the server never answers: cancel from the client.
                watchdog = None
                try:
                    if conn.closed:
                        conn = connections.enter_context(closing(connect()))
                    # The transaction pooler (6543) ignores PGOPTIONS: set limits per transaction.
                    with conn.cursor() as cur:
                        cur.execute(_MADRID_TX_LIMITS)
                    watchdog = threading.Timer(_MADRID_TX_WATCHDOG_S, _cancel_quietly, (conn,))
                    watchdog.daemon = True
                    watchdog.start()
                    result = action(conn)
                    conn.commit()
                    return result
                except (psycopg2.InterfaceError, psycopg2.OperationalError,
                        psycopg2.errors.ReadOnlySqlTransaction) as exc:
                    code = exc.pgcode or ""
                    read_only = isinstance(exc, psycopg2.errors.ReadOnlySqlTransaction)
                    if not conn.closed:
                        if read_only:
                            conn.close()
                        else:
                            try:
                                conn.rollback()
                            except (psycopg2.InterfaceError, psycopg2.OperationalError):
                                conn.close()
                    transient = read_only or not code or code.startswith("08") or code in {"40001", "40P01", "55P03", "57014", "57P01"}
                    if attempt == 3 or not transient:
                        raise
                    print(f"Madrid: {label} interrumpido ({code or type(exc).__name__}), reintento {attempt + 1}/3",
                          flush=True)
                    time.sleep(10 * attempt)
                finally:
                    if watchdog is not None:
                        watchdog.cancel()

        def prepare_history(c):
            with c.cursor() as cur:
                _ensure_semantic_history(cur)

        transaction("registro del municipio", lambda c: save_municipio_from_manifest(manifest, conn=c))
        run_id = start_ingest_run(scraper, manifest.slug, conn=conn)
        conn.commit()
        try:
            transaction("preparación del histórico", prepare_history)
            for offset in range(0, len(projects), batch_size):
                batch = projects[offset:offset + batch_size]
                batch_children = [children_by_id[row["id"]] for row in batch if row["id"] in children_by_id]

                def save_batch(c):
                    return (
                        save_proyectos(batch, conn=c, semantic_history_prepared=True),
                        save_proyecto_hijas(batch_children, conn=c),
                    )

                written, batch_counts = transaction(f"lote de proyectos {offset // batch_size + 1}", save_batch)
                counts.update(proyecto=written, **batch_counts)
                print(f"Madrid: {offset + len(batch)}/{len(projects)} proyectos procesados", flush=True)

            counts["documento"] = transaction("documentos", lambda c: save_documentos(documents, conn=c))
            if not projects_only:
                report = sync_snapshot(conn, licenses, apply=True, current_only=True)
                if report["status"] not in {"applied", "unchanged"}:
                    raise RuntimeError("Madrid: no se completó la reconciliación de licencias")
                counts["licencia"] = report["rows"] if report["status"] == "applied" else 0
                touch_last_ingest_at(manifest.slug, conn=conn)
            finish_ingest_run(run_id, status="ok", rows_upserted=dict(counts), conn=conn)
            conn.commit()
        except Exception as exc:
            # Already committed batches survive. Keep the previous freshness stamp.
            try:
                if conn.closed:
                    with closing(connect()) as recovery, recovery:
                        finish_ingest_run(run_id, status="error", rows_upserted=dict(counts),
                                          error=str(exc), conn=recovery)
                else:
                    conn.rollback()
                    finish_ingest_run(run_id, status="error", rows_upserted=dict(counts),
                                      error=str(exc), conn=conn)
                    conn.commit()
            except Exception as reporting_error:
                print(f"Madrid: no se pudo registrar el fallo de ingesta: {reporting_error}", flush=True)
            raise
    return {"upserted": dict(counts), "status": "ok",
            **({"madrid_licenses": report} if report else {})}


def sync_municipio_output(
    slug: str, *, dry_run: bool = False, conn=None, manifest=None,
    madrid_licenses: Literal["full", "current", "skip"] = "full",
) -> dict[str, Any]:
    """Lee output/municipios/<slug>/*.jsonl y hace upsert. Lo usa el post-merge de cada PR."""
    from municipio.manifest import load_manifest

    manifest = manifest or load_manifest(slug)
    madrid_refresh = madrid_licenses != "full"
    if madrid_refresh and manifest.slug != "madrid":
        raise ValueError("El modo de refresco de Madrid solo se aplica a Madrid capital")
    if madrid_refresh and conn is not None:
        raise ValueError("El refresco de Madrid gestiona y confirma sus propios lotes")
    out_dir = manifest.output_dir
    proyectos_raw = _read_jsonl(out_dir / "proyectos.jsonl")
    licencias_raw = [] if madrid_licenses == "skip" else _read_jsonl(out_dir / "licencias.jsonl")
    if madrid_refresh and not proyectos_raw:
        raise ValueError("Madrid: el refresco requiere proyectos de SIGMA")
    if madrid_licenses == "current" and not licencias_raw:
        raise ValueError("Madrid: faltan las licencias y declaraciones de los CSV actuales")
    stats: dict[str, Any] = {
        "slug": slug,
        "nombre": manifest.nombre,
        "proyectos": len(proyectos_raw),
        "licencias": len(licencias_raw),
        "dry_run": dry_run,
    }
    if not proyectos_raw and not licencias_raw:
        stats["status"] = "skipped"
        stats["reason"] = "sin datos en output/municipios"
        return stats

    proy_rows = []
    hijas_rows = []
    doc_rows = []
    for rec in proyectos_raw:
        mapped = portal_proyecto_row(rec, slug=manifest.slug, nombre=manifest.nombre)
        if not mapped:
            continue
        docs = mapped.pop("_docs", [])
        mapped.pop("_titulo", None)
        hijas = mapped.pop("_hijas", None)
        if hijas:
            hijas_rows.append({"id": mapped["id"], "_hijas": hijas})
        proy_rows.append(mapped)
        doc_fuente = "nti" if mapped.get("fuente") == "sigma" else "portal"
        for url in docs:
            doc_rows.append(
                {
                    "proyecto_id": mapped["id"],
                    "url": url,
                    "titulo": mapped.get("denominacion"),
                    "fuente": doc_fuente,
                }
            )
        if rec.get("url") and rec.get("url") not in docs:
            doc_rows.append(
                {
                    "proyecto_id": mapped["id"],
                    "url": rec["url"],
                    "titulo": mapped.get("denominacion"),
                    "fuente": doc_fuente,
                }
            )

    if madrid_refresh:
        geocoded = sum(row["has_geometry"] for row in proy_rows)
        if not geocoded:
            raise ValueError("Madrid: la validación geográfica no ha acreditado ningún ámbito SIGMA")
        print(f"Madrid: {len(proy_rows)} proyectos preparados, {geocoded} con geometría validada", flush=True)

    madrid_snapshot = manifest.slug == "madrid" and bool(licencias_raw)
    lic_rows = []
    for rec in licencias_raw:
        if not rec.get("id"):
            continue
        if not madrid_snapshot:
            row = dict(rec)
            row["_territorial_origin"] = {"municipio_slug": manifest.slug,
                "adapter": manifest.portal.adapter or "municipio-manifest", "url": manifest.portal.base_url}
            row["municipio_slug"] = rec.get("municipio_slug") or manifest.slug
            row["fuente"] = rec.get("fuente") or rec.get("source") or "ayuntamiento"
            lic_rows.append(row)
        if rec.get("pdf_url"):
            doc_rows.append(
                {
                    "url": rec["pdf_url"],
                    "titulo": rec.get("titulo"),
                    "fuente": "portal",
                }
            )

    stats["proyectos_mapped"] = len(proy_rows)
    stats["licencias_mapped"] = sum(bool(row.get("id")) for row in licencias_raw) if madrid_snapshot else len(lic_rows)
    stats["documentos"] = len(doc_rows)
    stats["hijas"] = len(hijas_rows)
    if dry_run:
        stats["status"] = "dry_run"
        return stats
    if not available():
        stats["status"] = "skipped"
        stats["reason"] = "sin SUPABASE_DB_URL"
        return stats

    if madrid_refresh:
        return {**stats, **_publish_madrid(manifest, proy_rows, hijas_rows, doc_rows, licencias_raw,
                                          projects_only=madrid_licenses == "skip")}

    with IngestSession("municipio", municipio_slug=manifest.slug, conn=conn) as ses:
        ses.save_municipio_from_manifest(manifest)
        ses.save_proyectos(proy_rows)
        if hijas_rows:
            for key, n in save_proyecto_hijas(hijas_rows, conn=ses.conn).items():
                ses._bump(key, n)
        if madrid_snapshot:
            from db.madrid_license_snapshot import sync_snapshot
            report = sync_snapshot(ses.conn, licencias_raw, apply=True)
            stats["madrid_licenses"] = report
            ses._bump("licencia", report["rows"])
        else:
            inm_ids = save_inmuebles(lic_rows, conn=ses.conn)
            if inm_ids:
                ses._bump("inmueble", len(inm_ids))
                for row in lic_rows:
                    ndp = str(row.get("ndp_edificio") or "")
                    if ndp and ndp in inm_ids:
                        row["inmueble_id"] = inm_ids[ndp]
            ses.save_licencias(lic_rows)
        ses.save_documentos(doc_rows)
        touch_last_ingest_at(manifest.slug, conn=ses.conn)
        stats["upserted"] = dict(ses.counts)
    stats["status"] = "ok"
    return stats


def ingest_madrid_after_proyectos(cur, *, docs: list, bocm_pub: list) -> dict[str, int]:
    """Marca origen SIGMA sin tocar filas de ayuntamiento; copia docs/BOCM al esquema de ingesta."""
    cur.execute(
        f"""
        INSERT INTO {SCHEMA}.municipio (slug, nombre, provincia, comunidad_autonoma)
        VALUES ('madrid', 'Madrid', 'Madrid', 'comunidad-madrid')
        ON CONFLICT (slug) DO NOTHING
        """
    )
    cur.execute(
        f"""
        UPDATE {SCHEMA}.proyecto
        SET municipio_slug = COALESCE(municipio_slug, 'madrid'),
            fuente = COALESCE(fuente, 'sigma'),
            id_origen = COALESCE(id_origen, id)
        WHERE COALESCE(catalog_source, '') <> 'ayuntamiento-portal'
          AND COALESCE(fuente, '') <> 'ayuntamiento'
        """
    )
    doc_rows = []
    for row in docs or []:
        if len(row) < 3 or not row[2]:
            continue
        doc_rows.append(
            {
                "proyecto_id": row[0],
                "url": row[2],
                "titulo": row[3] if len(row) > 3 else None,
                "fuente": (row[8] if len(row) > 8 else None) or "nti",
            }
        )
    n_docs = save_documentos(doc_rows, conn=cur.connection) if doc_rows else 0
    pubs = []
    for row in bocm_pub or []:
        if len(row) < 7:
            continue
        fecha = row[4]
        fecha_s = fecha.isoformat() if hasattr(fecha, "isoformat") else str(fecha or "")[:10]
        art = str(row[5] or "")
        boletin = str(row[3] or "bocm")
        pubs.append(
            {
                "id": publicacion_id(
                    boletin=boletin, fecha=fecha_s, art_num=art, fingerprint=str(row[1] or "")
                ),
                "boletin": boletin,
                "fecha": fecha_s or None,
                "art_num": art or None,
                "titulo": str(row[6] or ""),
                "proyecto_id": row[0],
                "es_relevante": row[7] if len(row) > 7 else None,
                "resumen": row[11] if len(row) > 11 else None,
                "raw": {"bocm_id": row[1], "match_type": row[12] if len(row) > 12 else None},
            }
        )
    n_pub = save_publicaciones(pubs, conn=cur.connection) if pubs else 0
    return {"documento": n_docs, "publicacion": n_pub}
