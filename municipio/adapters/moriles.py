"""Read the official Moriles EPRINSA electronic notice board."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.eprinsa.es/moriles/tablon-de-edictos"
TOKEN_API = "https://apis.dipucordoba.es/apitokenv3"
API_HOST = "https://moriles-ofvirtual.e-admin.es/apisolicitador/secureApp/tablon"
PAGE_SIZE = 8
MAX_PAGES_PER_LIST = 200
HEADERS = {
    "Origin": "https://sede.eprinsa.es",
    "Referer": "https://sede.eprinsa.es/",
    "Accept": "application/vnd.api+json",
    "Content-Type": "application/vnd.api+json",
    "entity": "moriles",
}


def _token(session: requests.Session) -> str:
    token_headers = {**HEADERS, "Authorization": "Bearer"}
    data = __import__("base64").b64encode(b'{"app":"sede","entity":"moriles"}').decode("ascii")
    response = session.get(
        f"{TOKEN_API}/create-hash",
        params=[("data", data), ("data", data)],
        headers=token_headers,
        timeout=30,
    )
    response.raise_for_status()
    hash_value = response.json()["data"]["attributes"]["hash"]
    response = session.post(
        f"{TOKEN_API}/api/sessions?jsonapi=1",
        json={"data": {"type": "tokens", "attributes": {
            "app": "sede", "entity": "moriles", "hash": hash_value,
        }}},
        headers=token_headers,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["data"]["id"]


def _iso_date(raw: Any) -> str | None:
    if not raw:
        return None
    value = str(raw).strip()
    localized = re.search(r"\b[A-Z][a-z]{2}\s+([A-Z][a-z]{2})\s+(\d{1,2})\s+\d{2}:\d{2}:\d{2}\s+(?:CET|CEST)\s+(\d{4})\b", value)
    if localized:
        months = {name: index for index, name in enumerate(
            ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1
        )}
        month = months.get(localized.group(1))
        if month:
            try:
                return datetime(int(localized.group(3)), month, int(localized.group(2))).date().isoformat()
            except ValueError:
                return None
    for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", value)
    return "-".join(m.groups()) if m else None


def _request_list(session: requests.Session, token: str, page: int, vigente: bool) -> dict[str, Any]:
    query = urlencode({"pNumPag": page, "pTamanoPag": PAGE_SIZE, "pVigentes": "S" if vigente else "N"})
    response = session.get(
        f"{API_HOST}/anuncios?{query}",
        headers={**HEADERS, "Authorization": f"Bearer {token}", "Accept": "*/*"},
        timeout=45,
    )
    response.raise_for_status()
    value = response.json()
    if not isinstance(value.get("data"), list) or not isinstance(value.get("meta", {}).get("totalCount"), int):
        raise ValueError("Respuesta inesperada del tablón de Moriles")
    return value


def parse_page(payload: dict[str, Any], *, board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    included = {str(item.get("id")): item.get("attributes", {}) for item in payload.get("included", [])
                if item.get("type") == "documentos"}
    rows = []
    for item in payload.get("data", []):
        if item.get("type") != "anuncios":
            continue
        attrs = item.get("attributes") or {}
        doc_ids = [str(d.get("id")) for d in (item.get("relationships", {}).get("documentosAnuncio", {}).get("data") or [])]
        announcement_id = str(item.get("id") or "")
        detail_url = f"{board_url}/edicto/{announcement_id}"
        attachments = [{"documento_id": doc_id, "nombre": included.get(doc_id, {}).get("documento"), "url": detail_url}
                       for doc_id in doc_ids]
        record: dict[str, Any] = {
            "id": "eprinsa-moriles-edict-" + announcement_id,
            "fuente": "sede_eprinsa_moriles",
            "documento_id": announcement_id,
            "url": detail_url,
            "url_fuente": board_url,
            "titulo": attrs.get("titulo"),
            "descripcion": attrs.get("descripcion"),
            "emisor": attrs.get("emitidoPor"),
            "categoria": attrs.get("categoria"),
            "fecha_publicacion": _iso_date(attrs.get("fecha")),
            "adjuntos": attachments,
            "documentos": [included.get(doc_id, {}).get("documento") for doc_id in doc_ids],
            "raw": attrs,
        }
        for key in ("expediente", "procedimiento", "fechaFin", "fechaInicio"):
            if attrs.get(key):
                record[key] = _iso_date(attrs[key]) if key.startswith("fecha") else attrs[key]
        rows.append(record)
    return rows


def read_moriles_board(
    board_url: str = BOARD_URL,
    *,
    session: requests.Session | None = None,
    max_pages_per_list: int = MAX_PAGES_PER_LIST,
) -> BoardResult:
    """Return current and archived items, with an explicit partial-read flag."""
    http = session or requests.Session()
    token = _token(http)
    collected: dict[str, dict[str, Any]] = {}
    pages_visited = 0
    truncated = False
    for vigente in (True, False):
        try:
            first = _request_list(http, token, 1, vigente)
        except (requests.RequestException, ValueError, KeyError):
            if not collected:
                raise
            truncated = True
            continue
        total = first["meta"]["totalCount"]
        pages_needed = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        page_limit = min(pages_needed, max_pages_per_list)
        if pages_needed > max_pages_per_list:
            truncated = True
        for page_no in range(1, page_limit + 1):
            try:
                payload = first if page_no == 1 else _request_list(http, token, page_no, vigente)
            except (requests.RequestException, ValueError, KeyError):
                truncated = True
                break
            pages_visited += 1
            rows = parse_page(payload, board_url=board_url)
            for row in rows:
                collected.setdefault(row["id"], row)
            if page_no < page_limit and not rows:
                truncated = True
                break
    return BoardResult(board_url=board_url, anuncios=list(collected.values()), clicks=pages_visited, truncated=truncated)


class MorilesAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_moriles_board(board_url)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un inventario municipal completo de planeamiento"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
