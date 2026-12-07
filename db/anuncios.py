"""Ingesta de anuncios de tablón en homes.anuncio.

Lee ``output/municipios/<slug>/anuncios.jsonl`` (escrito por
``municipio.anuncios_runner``) y hace upsert. Independiente de la ingesta de
proyectos y licencias: no toca ``last_ingest_at``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from psycopg2.extras import Json, execute_values

from ingest import DB_DIR, SCHEMA, _owned_conn, available, save_municipio_from_manifest, touch_last_ingest_at

COLUMNS = (
    "id", "municipio_slug", "fuente", "sede", "documento_id", "url", "titulo", "descripcion",
    "expediente", "procedimiento", "categoria", "fecha_publicacion", "fecha_fin",
    "clase", "subclase", "clase_regla", "clase_version", "raw",
)
# Campos que vienen del tablón; el resto del registro va a ``raw``.
_FIELDS = set(COLUMNS) - {"raw"}
_CLASSIFICATION_FIELDS = ("clase", "subclase", "clase_regla", "clase_version")


def ensure_schema(cur) -> None:
    cur.execute((DB_DIR / "schema_anuncio.sql").read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _row(rec: dict[str, Any], slug: str) -> tuple:
    rec = {**rec, "municipio_slug": rec.get("municipio_slug") or slug}
    rec["titulo"] = (str(rec.get("titulo") or "").strip() or "(sin título)")[:1000]
    raw = {k: v for k, v in rec.items() if k not in _FIELDS}
    return tuple(Json(raw) if col == "raw" else rec.get(col) for col in COLUMNS)


def save_anuncios(slug: str, rows: list[dict[str, Any]], *, complete: bool, fuente: str = "gestiona",
                  conn=None, refresh_manifest=None) -> dict[str, int]:
    """Upsert de una lectura del tablón.

    ``complete`` indica que se leyó el tablón entero (sin truncar). Solo
    entonces se marcan como retirados los anuncios que ya no aparecen. No se
    pisa ``visible_radar`` ni las clasificaciones manuales o de investigaciones.
    """
    values = [_row(r, slug) for r in rows if r.get("id")]
    with _owned_conn(conn) as c, c.cursor() as cur:
        ensure_schema(cur)
        inserted = 0
        if values:
            cols = ", ".join(COLUMNS)
            updates = [f"{col} = EXCLUDED.{col}" for col in COLUMNS
                       if col != "id" and col not in _CLASSIFICATION_FIELDS]
            updates.extend(
                f"{col} = CASE WHEN {SCHEMA}.anuncio.clase_regla IN ('manual', 'investigacion')"
                f" THEN {SCHEMA}.anuncio.{col} ELSE EXCLUDED.{col} END"
                for col in _CLASSIFICATION_FIELDS
            )
            result = execute_values(
                cur,
                f"""INSERT INTO {SCHEMA}.anuncio ({cols}) VALUES %s
                    ON CONFLICT (id) DO UPDATE SET {', '.join(updates)},
                      last_seen_at = now(),
                      retirado_at = NULL,
                      updated_at = now()
                    RETURNING (xmax = 0)""",
                values,
                fetch=True,
            )
            inserted = sum(1 for (is_new,) in result if is_new)
        retired = 0
        if complete:
            cur.execute(
                f"""UPDATE {SCHEMA}.anuncio SET retirado_at = now(), updated_at = now()
                    WHERE municipio_slug = %s AND fuente = %s AND retirado_at IS NULL
                      AND NOT (id = ANY(%s))""",
                (slug, fuente, [v[0] for v in values]),
            )
            retired = cur.rowcount
        if refresh_manifest is not None:
            save_municipio_from_manifest(refresh_manifest, conn=c)
            touch_last_ingest_at(slug, conn=c)
    return {"anuncios": len(values), "nuevos": inserted, "retirados": retired}


def sync_municipio_anuncios(manifest, *, dry_run: bool = False, conn=None,
                            only_announcements: bool = False) -> dict[str, Any]:
    out_dir = manifest.output_dir
    rows = _read_jsonl(out_dir / "anuncios.jsonl")
    state_path = out_dir / "anuncios_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    stats: dict[str, Any] = {"anuncios": len(rows)}
    if not rows and not state.get("complete"):
        return {**stats, "status": "skipped", "reason": "sin anuncios"}
    if dry_run:
        return {**stats, "status": "dry_run"}
    if not available():
        return {**stats, "status": "skipped", "reason": "sin SUPABASE_DB_URL"}
    refresh = {"refresh_manifest": manifest} if only_announcements else {}
    stats.update(save_anuncios(manifest.slug, rows, complete=bool(state.get("complete")),
                               fuente=state.get("fuente") or "gestiona", conn=conn, **refresh))
    stats["status"] = "ok"
    return stats
