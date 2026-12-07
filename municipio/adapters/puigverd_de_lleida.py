"""Capture Puigverd de Lleida's public municipal notice boards.

The current board is Gestiona. The municipality also links a dedicated e-TAULER
mirror/archive hosted by the Consorci AOC; its public API exposes active and
historical notices in pages of ten.
"""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

INE_CODE = "25182"
GESTIONA_BOARD = "https://puigverdlleida.eadministracio.cat/board/"
ETAULER_ROOT = "https://tauler.seu-e.cat"
ETAULER_BOARD = f"{ETAULER_ROOT}/inici?idEns=2518260009"
ETAULER_API = f"{ETAULER_ROOT}/api"
USER_AGENT = "homes-municipio-puigverd-de-lleida/1.0"
PAGE_LIMIT = 500
RPUC_API = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta"
RPUC_SEARCH = f"{RPUC_API}/basica"
RPUC_DETAIL = f"{RPUC_API}/detall"
RPUC_DOCUMENTS = f"{RPUC_API}/documents"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    value = value.strip()
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        match = _DMY.fullmatch(value)
        if not match:
            return None
        try:
            return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
        except ValueError:
            return None


def _slug_text(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode()
    return " ".join(text.casefold().split())


def _get_json(url: str, *, timeout: float = 30) -> dict[str, Any]:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        payload = response.read(2_000_001)
    if len(payload) > 2_000_000:
        raise ValueError(f"respuesta demasiado grande: {url}")
    parsed = json.loads(payload.decode("utf-8"))
    if not isinstance(parsed, dict):
        raise ValueError(f"respuesta JSON no válida: {url}")
    return parsed


def _project_date(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        return None


def parse_rpuc_project(summary: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize an RPUC plan record; retain source dates and document names."""
    detail = detail or {}
    code = str(summary.get("codi") or "").strip()
    municipality = str(summary.get("municipi") or "").strip()
    title = str(summary.get("tema") or "").strip()
    if not code or not title:
        raise ValueError("RPUC record is missing code or title")
    source_url = f"https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/{code}"
    documents = detail.get("documents") if isinstance(detail.get("documents"), list) else []
    doc_links = [
        {
            "nombre": str(document.get("nomDocument") or "documento"),
            "url": f"{RPUC_DOCUMENTS}?{urlencode({'documentId': document['idDocument'], 'downloadType': 'inline', 'idioma': 'ca'})}",
        }
        for document in documents
        if isinstance(document, dict) and document.get("idDocument") is not None
    ]
    return {
        "id": f"puigverd-rpuc-{INE_CODE}-{code}",
        "municipio": "Puigverd de Lleida",
        "codigo_ine": INE_CODE,
        "titulo": title,
        "tipo": summary.get("instrumentca") or detail.get("instrumentca"),
        "fase": "vigente" if summary.get("vigencia") == "SI" else None,
        "fecha": None,
        "fecha_publicacion": _project_date(detail.get("dataPublicacio")),
        "fecha_acuerdo": _project_date(detail.get("dataAprovacio")),
        "url": source_url,
        "url_documento": doc_links[0]["url"] if doc_links else None,
        "documentos": doc_links,
        "source": "generalitat_rpuc",
        "origen": "planejament_urbanistic",
        "expediente": detail.get("numComplet") or summary.get("nomComplet"),
        "competencia": detail.get("competenciaCA"),
        "rang": detail.get("rang"),
        "vigencia": summary.get("vigencia"),
        "descripcion": title,
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
    }


def read_rpuc_projects(
    *,
    fetch_json: Callable[[str], dict[str, Any]] = _get_json,
    page_size: int = 20,
    page_limit: int = PAGE_LIMIT,
) -> list[dict[str, Any]]:
    """Read all RPUC search pages and retain records attributed to Puigverd."""
    summaries: dict[str, dict[str, Any]] = {}
    total: int | None = None
    for page in range(page_limit):
        params = urlencode({
            "tema": "", "comarca": "33", "municipi": INE_CODE, "idioma": "ca",
            "firstRecord": page * page_size, "rpp": page_size, "sortDirection": "-1",
        })
        payload = fetch_json(f"{RPUC_SEARCH}?{params}")
        rows = payload.get("llistat")
        if not isinstance(rows, list) or not isinstance(payload.get("totals"), int):
            raise ValueError("RPUC returned an incomplete search page")
        total = payload["totals"]
        for row in rows:
            if not isinstance(row, dict) or str(row.get("municipi") or "").strip() != "Puigverd de Lleida":
                continue
            code = str(row.get("codi") or "").strip()
            if code:
                summaries.setdefault(code, row)
        if page * page_size + len(rows) >= total:
            break
        if not rows:
            raise ValueError("RPUC pagination ended before its reported total")
    else:
        raise ValueError("RPUC pagination cap reached")
    if total is None:
        raise ValueError("RPUC returned no pages")

    projects = []
    for code, summary in summaries.items():
        if summary.get("vigencia") != "SI":
            continue
        detail_params = urlencode({"codiExpedient": code, "idioma": "ca", "cercaPublic": "false"})
        detail = fetch_json(f"{RPUC_DETAIL}?{detail_params}")
        projects.append(parse_rpuc_project(summary, detail))
    return projects


def _classification_text(items: Any) -> str | None:
    if not isinstance(items, list):
        return None
    values = []
    for item in items:
        if not isinstance(item, dict):
            continue
        parts = [item.get("concepte"), item.get("categoria"), item.get("subcategoria")]
        value = " — ".join(str(part).strip() for part in parts if part and str(part).strip())
        if value:
            values.append(value)
    return "; ".join(values) or None


def _attachment_links(detail: dict[str, Any], edicte_id: str) -> list[dict[str, str]]:
    links: list[dict[str, str]] = []
    seen: set[str] = set()
    documents = detail.get("documents")
    if isinstance(documents, list):
        for document in documents:
            if not isinstance(document, dict):
                continue
            for key, label in (("uuidEdicte", "edicte"), ("uuidDiligencia", "diligència")):
                uuid = str(document.get(key) or "").strip()
                if uuid and uuid not in seen:
                    seen.add(uuid)
                    links.append({
                        "nombre": label,
                        "url": f"{ETAULER_API}/documents/{uuid}/info?ens=2518260009",
                    })
    for collection in ("adjunts", "referencies"):
        values = detail.get(collection)
        if not isinstance(values, list):
            continue
        for item in values:
            if not isinstance(item, dict):
                continue
            uuid = str(item.get("uuid") or "").strip()
            url = str(item.get("url") or "").strip()
            if uuid and uuid not in seen:
                seen.add(uuid)
                links.append({"nombre": str(item.get("descripcio") or "documento"),
                              "url": f"{ETAULER_API}/documents/{uuid}/info?ens=2518260009"})
            elif url:
                links.append({"nombre": str(item.get("descripcio") or "referencia"), "url": url})
    return links


def parse_etauler_item(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize one e-TAULER public record without deriving missing metadata."""
    detail = detail or {}
    record = {**item, **detail}
    edicte_id = str(record.get("id_edicte") or "").strip()
    title = str(record.get("titol") or "").strip()
    if not edicte_id or not title:
        raise ValueError("edicte e-TAULER sense identificador o títol")
    source_url = f"{ETAULER_ROOT}/detall?idEns=2518260009&idEdicte={edicte_id}"
    classifications = record.get("classificacions") or []
    tags = record.get("tags") if isinstance(record.get("tags"), list) else []
    description = record.get("descripcio")
    return {
        "id": f"puigverd-etau-{edicte_id}",
        "fuente": "etauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": edicte_id,
        "url": source_url,
        "titulo": title,
        "descripcion": str(description).strip() if description else None,
        "fecha_publicacion": _iso(record.get("data_publicacio")),
        "fecha_fin": _iso(record.get("data_retirada")),
        "categoria": _classification_text(classifications),
        "clasificaciones_originales": classifications,
        "procedimiento": record.get("procediment"),
        "expediente": record.get("expedient"),
        "tags_originales": tags,
        "adjuntos": _attachment_links(record, edicte_id),
        "fuente_url": ETAULER_BOARD,
        "pagina_fuente": source_url,
        "fuente_original": "etauler",
    }


def read_etauler(
    *,
    fetch_json: Callable[[str], dict[str, Any]] = _get_json,
    page_limit: int = PAGE_LIMIT,
) -> BoardResult:
    """Read all e-TAULER pages and each notice's public attachment metadata."""
    records: dict[str, dict[str, Any]] = {}
    truncated = False
    clicks = 0
    total_pages: int | None = None
    for page in range(page_limit):
        query = urlencode({"ens": "2518260009", "locale": "ca", "page": page})
        page_url = f"{ETAULER_API}/edictes?{query}"
        try:
            payload = fetch_json(page_url)
        except Exception:
            truncated = True
            break
        rows = payload.get("edictes")
        if not isinstance(rows, list):
            truncated = True
            break
        if total_pages is None:
            try:
                total_pages = int(payload["totalPages"])
            except (KeyError, TypeError, ValueError):
                truncated = True
                break
        if int(payload.get("currentPage", page)) != page:
            truncated = True
            break
        clicks += 1
        for row in rows:
            if isinstance(row, dict) and row.get("id_edicte"):
                records.setdefault(str(row["id_edicte"]), row)
        if page + 1 >= total_pages:
            break
        if not rows:
            truncated = True
            break
    else:
        truncated = True
    if total_pages is not None and clicks < total_pages:
        truncated = True

    normalized: list[dict[str, Any]] = []
    for edicte_id, item in records.items():
        detail_url = f"{ETAULER_API}/edictes/{edicte_id}?ens=2518260009&locale=ca"
        try:
            detail = fetch_json(detail_url)
        except Exception:
            detail = {}
            truncated = True
        try:
            normalized.append(parse_etauler_item(item, detail))
        except (TypeError, ValueError):
            truncated = True
    return BoardResult(ETAULER_BOARD, normalized, clicks, truncated)


def _dedupe_union(groups: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    semantic: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for group in groups:
        for row in group:
            if row["id"] in by_id:
                continue
            title = _slug_text(row.get("titulo"))
            pubdate = str(row.get("fecha_publicacion") or "")
            enddate = str(row.get("fecha_fin") or "")
            expediente = _slug_text(row.get("expediente"))
            key = (title, pubdate, enddate, expediente)
            # Only merge records with an explicit publication date. Date-less
            # similarly titled notices may be separate publications.
            if title and pubdate and key in semantic:
                existing = semantic[key]
                urls = existing.setdefault("fuentes_urls", [existing.get("url")])
                if row.get("url") and row["url"] not in urls:
                    urls.append(row["url"])
                existing.setdefault("fuentes_ids", [existing["id"]]).append(row["id"])
                by_id[row["id"]] = existing
                continue
            by_id[row["id"]] = row
            result.append(row)
            if title and pubdate:
                semantic[key] = row
    return result


class PuigverdDeLleidaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.puigverdlleida.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the full Gestiona board with the municipal e-TAULER archive."""
        gestiona = read_board(board_url)
        etauler = read_etauler()
        gestiona_rows = [
            {**row, "fuente_original": "gestiona", "fuente_url": board_url,
             "pagina_fuente": row.get("url") or board_url}
            for row in gestiona.anuncios
        ]
        combined = _dedupe_union([gestiona_rows, etauler.anuncios])
        return BoardResult(
            board_url=board_url,
            anuncios=combined,
            clicks=gestiona.clicks + etauler.clicks,
            truncated=gestiona.truncated or etauler.truncated,
        )

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public municipal licence feed")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write_projects(out_jsonl: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {"status": "ok", "rows": len(rows), "source": RPUC_SEARCH,
                "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl, read_rpuc_projects())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
