"""Public AOC e-Tauler reader for Fogars de la Selva.

The official municipal page links to the AOC e-Tauler, whose public API
provides a paginated active and historical notice archive.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_CODE = "808260009"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=808260009"
API_URL = "https://tauler.seu-e.cat/api"
USER_AGENT = "homes-municipio-fogars-de-la-selva/1.0"
DATE_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def iso_date(value: Any) -> str | None:
    """Normalize dates explicitly returned by AOC; leave unknowns empty."""
    if not value:
        return None
    text = str(value).strip()
    try:
        return datetime.strptime(text, "%Y-%m-%d").date().isoformat()
    except ValueError:
        match = DATE_DMY.fullmatch(text)
        if not match:
            return None
        try:
            day, month, year = map(int, match.groups())
            return datetime(year, month, day).date().isoformat()
        except ValueError:
            return None


def parse_notice(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Map one list/detail pair to the shared announcement record shape."""
    detail = detail or {}
    notice_id = str(item.get("id_edicte") or detail.get("id_edicte") or "")
    if not notice_id:
        raise ValueError("AOC notice is missing id_edicte")
    classifications = detail.get("classificacions") or item.get("classificacions") or []
    categories = [dict(row) for row in classifications if isinstance(row, dict)]
    materias = [x for x in categories if str(x.get("concepte") or "").casefold() == "matèries"]
    doc_ids = []
    for doc in detail.get("documents") or []:
        if isinstance(doc, dict):
            doc_ids.extend(str(doc[k]) for k in ("uuidEdicte", "uuidDiligencia") if doc.get(k))
    attachments = []
    for attachment in detail.get("adjunts") or []:
        if isinstance(attachment, dict):
            attachments.append({
                "titulo": attachment.get("nom") or attachment.get("titol") or attachment.get("filename"),
                "url": attachment.get("url"),
            })
    return {
        "id": "fogars-e-tauler-" + hashlib.sha256(f"{ENS_CODE}:{notice_id}".encode()).hexdigest()[:24],
        "fuente": "aoc_e_tauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": f"https://tauler.seu-e.cat/detall?idEns={ENS_CODE}&idEdicte={notice_id}",
        "url_fuente": BOARD_URL,
        "titulo": detail.get("titol") or item.get("titol") or "",
        "descripcion": detail.get("descripcio") or item.get("descripcio") or "",
        "fecha_publicacion": iso_date(detail.get("data_publicacio") or item.get("data_publicacio")),
        "fecha_fin": iso_date(detail.get("data_retirada") or item.get("data_retirada")),
        "categoria": [f"{x.get('categoria')} / {x.get('subcategoria')}".strip(" /") for x in materias],
        "clasificaciones_originales": categories,
        "expediente": detail.get("expediente") or item.get("expediente"),
        "procedimiento": detail.get("procedimiento") or item.get("procedimiento"),
        "documentos": [
            {"id": uuid, "url": f"{API_URL}/documents/{uuid}/info?ens={ENS_CODE}"}
            for uuid in doc_ids
        ],
        "adjuntos": attachments,
        "etiquetas": detail.get("tags") or item.get("tags") or [],
    }


def crawl_pages(
    fetch_json: Callable[[str, dict[str, Any] | None], dict[str, Any]],
    *,
    api_url: str = API_URL,
    ens_code: str = ENS_CODE,
    locale: str = "ca",
) -> BoardResult:
    """Read all pages and detail metadata; injectable network for tests."""
    board_url = f"https://tauler.seu-e.cat/inici?idEns={ens_code}"
    query = {"ens": ens_code, "locale": locale}
    first = fetch_json(f"{api_url}/edictes?{urlencode({**query, 'page': 1})}", None)
    total_pages = first.get("totalPages")
    total_notices = first.get("totalEdictes")
    if not isinstance(total_pages, int) or total_pages < 1:
        raise ValueError("AOC e-Tauler response has no valid totalPages")
    rows_by_id: dict[str, dict[str, Any]] = {}
    truncated = False
    pages_visited = 1
    for page in range(1, total_pages + 1):
        try:
            page_data = first if page == 1 else fetch_json(
                f"{api_url}/edictes?{urlencode({**query, 'page': page})}", None
            )
            pages_visited = page
            items = page_data.get("edictes")
            if not isinstance(items, list):
                raise ValueError("AOC page is missing edictes list")
        except Exception:
            truncated = True
            break
        for item in items:
            if not isinstance(item, dict) or not item.get("id_edicte"):
                truncated = True
                continue
            nid = str(item["id_edicte"])
            try:
                detail = fetch_json(f"{api_url}/edictes/{nid}?{urlencode(query)}", None)
                rows_by_id.setdefault(nid, parse_notice(item, detail))
            except Exception:
                # Keep the full list entry even if optional detail metadata fails.
                try:
                    rows_by_id.setdefault(nid, parse_notice(item))
                except Exception:
                    truncated = True
                truncated = True
    if isinstance(total_notices, int) and len(rows_by_id) < total_notices:
        truncated = True
    return BoardResult(board_url=board_url, anuncios=list(rows_by_id.values()), clicks=pages_visited, truncated=truncated)


class FogarsDeLaSelvaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for Fogars de la Selva's official public notice board."""

    @staticmethod
    def _fetch_json(url: str, _body: dict[str, Any] | None) -> dict[str, Any]:
        response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        response.raise_for_status()
        value = response.json()
        if not isinstance(value, dict):
            raise ValueError("AOC returned a non-object JSON response")
        return value

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") not in {BOARD_URL.rstrip("/"), "https://tauler.seu-e.cat/inici"}:
            raise ValueError(f"Unexpected Fogars e-Tauler board URL: {board_url}")
        return crawl_pages(self._fetch_json)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No reliable separate planning/licence feed configured"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
