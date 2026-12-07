"""Térmens municipal notices from Gestiona and the dedicated AOC e-TAULER."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
from typing import Any, Callable
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = "https://termens.eadministracio.cat/board/"
ETAULER = "https://tauler.seu-e.cat"
ENS_ID = "2522060009"
LIST_API = f"{ETAULER}/api/edictes"
PAGE_SIZE = 10
MAX_PAGES = 100
USER_AGENT = "homes-municipio-termens/1.0"


def _json(url: str, *, timeout: float = 30) -> dict[str, Any]:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(req, timeout=timeout) as response:
        return json.loads(response.read(4_000_001).decode("utf-8"))


def _document_links(documents: list[Any]) -> list[dict[str, str]]:
    links = []
    for document in documents:
        if not isinstance(document, dict):
            continue
        for field in ("uuidEdicte", "uuidDiligencia"):
            uuid = document.get(field)
            if uuid:
                links.append({
                    "tipo": "diligencia" if field == "uuidDiligencia" else "documento",
                    "uuid": str(uuid),
                    "url": f"{ETAULER}/api/documents/{uuid}/info?ens={ENS_ID}",
                })
    return links


def parse_etauler_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int, int]:
    """Normalize one public API page without filtering notices or categories."""
    notices = payload.get("edictes")
    if not isinstance(notices, list):
        raise ValueError("e-TAULER response has no edictes list")
    total_pages = payload.get("totalPages")
    current_page = payload.get("currentPage")
    if not isinstance(total_pages, int) or not isinstance(current_page, int):
        raise ValueError("e-TAULER response has no pagination metadata")
    rows = []
    for item in notices:
        notice_id = str(item.get("id_edicte") or "").strip()
        title = str(item.get("titol") or "").strip()
        if not notice_id or not title:
            raise ValueError("e-TAULER notice missing its stable id or title")
        classifications = item.get("classificacions") or []
        categories = [c for c in classifications if isinstance(c, dict)]
        docs = item.get("documents") or []
        attachments = item.get("adjunts") or []
        rows.append({
            "id": f"etauler-termens-{notice_id}",
            "fuente": "etauler",
            "sede": "tauler.seu-e.cat/2522060009",
            "documento_id": notice_id,
            "url": f"{ETAULER}/detall?idEns={ENS_ID}&idEdicte={notice_id}",
            "titulo": title,
            "descripcion": item.get("descripcio"),
            "fecha_publicacion": item.get("data_publicacio"),
            "fecha_fin": item.get("data_retirada"),
            "categoria": next((c.get("categoria") for c in categories if c.get("categoria")), None),
            "procedimiento": next((c.get("subcategoria") for c in categories if c.get("subcategoria")), None),
            "clasificaciones_originales": categories,
            "estado_original": item.get("tags") or [],
            "referencias": item.get("referencies") or [],
            "documentos": _document_links(docs),
            "adjuntos": attachments,
            "expediente": item.get("expediente"),
        })
    return rows, current_page, total_pages


def _detail_fields(notice_id: str, *, get_json: Callable[[str], dict[str, Any]]) -> dict[str, Any]:
    query = urlencode({"ens": ENS_ID, "locale": "ca"})
    payload = get_json(f"{LIST_API}/{notice_id}?{query}")
    result: dict[str, Any] = {}
    for key in ("referencies", "documents", "adjunts", "classificacions", "tags", "esmena", "esmenat"):
        if payload.get(key) is not None:
            result[key] = payload[key]
    docs = payload.get("documents") or []
    result["documentos"] = _document_links(docs)
    # Detail endpoint documents are the authoritative attachment evidence.
    if payload.get("adjunts"):
        result["adjuntos"] = payload["adjunts"]
    return result


def read_etauler(*, get_json: Callable[[str], dict[str, Any]] = _json,
                 max_pages: int = MAX_PAGES) -> BoardResult:
    """Read every page of the official municipal archive, then enrich details."""
    query = urlencode({"ens": ENS_ID, "locale": "ca", "page": 1})
    first = get_json(f"{LIST_API}?{query}")
    first_rows, page, total_pages = parse_etauler_page(first)
    declared_total = first.get("totalEdictes")
    by_id = {row["id"]: row for row in first_rows}
    seen_pages = {page}
    truncated = total_pages > max_pages
    while page < min(total_pages, max_pages):
        next_page = page + 1
        query = urlencode({"ens": ENS_ID, "locale": "ca", "page": next_page})
        payload = get_json(f"{LIST_API}?{query}")
        rows, actual_page, reported_pages = parse_etauler_page(payload)
        if actual_page != next_page or actual_page in seen_pages or reported_pages != total_pages:
            truncated = True
            break
        seen_pages.add(actual_page)
        before = len(by_id)
        for row in rows:
            by_id.setdefault(row["id"], row)
        page = actual_page
        if len(by_id) == before and page < total_pages:
            truncated = True
            break
    if page < total_pages:
        truncated = True
    if isinstance(declared_total, int) and len(by_id) != declared_total:
        truncated = True

    # Detail records expose document references. A small bounded worker pool
    # keeps the public read practical while preserving each notice's attachments.
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {
            pool.submit(_detail_fields, row["documento_id"], get_json=get_json): row
            for row in by_id.values()
        }
        for future in as_completed(futures):
            try:
                futures[future].update(future.result())
            except (URLError, TimeoutError, ValueError, json.JSONDecodeError):
                truncated = True
    return BoardResult(ETAULER + f"/inici?idEns={ENS_ID}", list(by_id.values()),
                       clicks=max(0, len(seen_pages) - 1), truncated=truncated)


class TermensAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal read-only capture adapter."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.termens.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        current = read_board(board_url, delay_s=0)
        archive = read_etauler()
        merged: dict[str, dict[str, Any]] = {}
        for row in [*current.anuncios, *archive.anuncios]:
            merged.setdefault(str(row["id"]), row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(merged.values()),
            clicks=current.clicks + archive.clicks,
            truncated=current.truncated or archive.truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public register of granted licences")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # Current POUM is listed by the Generalitat and linked to its official RPUC record.
        rpuc_url = "https://territori.gencat.cat/ca/06_territori_i_urbanisme/planejament_urbanistic/pla_dordenacio_urbanistica_municipal_poum/poum/"
        row = {
            "id": "termens-poum-vigent",
            "municipio": "Térmens",
            "codigo_ine": "25220",
            "titulo": "Pla d'ordenació urbanística municipal de Térmens (POUM)",
            "tipo": "planeamiento urbanístico general",
            "fase": "vigente",
            "fecha": None,
            "fecha_publicacion": None,
            "url": rpuc_url,
            "url_documento": "https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/262235",
            "source": "Generalitat de Catalunya",
            "origen": "RPUC; registre oficial de planejament urbanístic",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No geometry parsed from the RPUC record",
        }
        return self._write(out_jsonl, [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write(out_jsonl: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    @classmethod
    def _write_empty(cls, out_jsonl: Path, reason: str) -> dict[str, Any]:
        result = cls._write(out_jsonl, [])
        result["disabled"] = True
        result["reason"] = reason
        return result
