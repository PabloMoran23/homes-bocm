"""Public Eprinsa notice board for La Guijarrosa, Córdoba."""
from __future__ import annotations

import base64
import hashlib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.eprinsa.es/guijarro/tablon-de-edictos"
ENTITY_ID = "guijarro"
ENTITY_SCHEME = "guijarrosa"
API_ROOT = "https://apis.dipucordoba.es"
OFVIRTUAL_ROOT = "https://guijarrosa-ofvirtual.e-admin.es/apisolicitador/secureApp/tablon"
PAGE_SIZE = 8
MAX_PAGES_PER_LIST = 500
USER_AGENT = "homes-municipio-la-guijarrosa/1.0"
MONTHS = {
    "Jan": 1,
    "Feb": 2,
    "Mar": 3,
    "Apr": 4,
    "May": 5,
    "Jun": 6,
    "Jul": 7,
    "Aug": 8,
    "Sep": 9,
    "Oct": 10,
    "Nov": 11,
    "Dec": 12,
}


class LaGuijarrosaBoardError(RuntimeError):
    """The official public board could not be read reliably."""


def _json_request(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    data: bytes | None = None,
    method: str | None = None,
    opener: Callable[..., Any] = urllib.request.urlopen,
) -> dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=data,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})},
        method=method,
    )
    try:
        with opener(request, timeout=30) as response:
            payload = response.read(8_000_001)
    except (OSError, urllib.error.URLError) as exc:
        raise LaGuijarrosaBoardError(f"{url}: {exc}") from exc
    if len(payload) > 8_000_000:
        raise LaGuijarrosaBoardError(f"{url}: response exceeded 8 MB")
    try:
        value = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LaGuijarrosaBoardError(f"{url}: invalid JSON response") from exc
    if not isinstance(value, dict):
        raise LaGuijarrosaBoardError(f"{url}: unexpected JSON root")
    return value


def _public_token(*, opener: Callable[..., Any] = urllib.request.urlopen) -> str:
    """Mint the anonymous public-site token used by Eprinsa's public board."""
    attributes = {"app": "sede", "entity": ENTITY_SCHEME}
    encoded = base64.b64encode(
        json.dumps(attributes, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).decode("ascii")
    hash_url = f"{API_ROOT}/apitokenv3/create-hash?{urllib.parse.urlencode({'data': encoded})}"
    hash_response = _json_request(hash_url, opener=opener)
    try:
        token_hash = str(hash_response["data"]["attributes"]["hash"])
    except (KeyError, TypeError) as exc:
        raise LaGuijarrosaBoardError("Eprinsa did not return a public token hash") from exc
    body = json.dumps(
        {"data": {"type": "token", "attributes": {**attributes, "hash": token_hash}}},
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    token_response = _json_request(
        f"{API_ROOT}/apitokenv3/api/sessions?jsonapi=1",
        headers={
            "entity": ENTITY_ID,
            "Content-Type": "application/vnd.api+json",
            "Accept": "application/vnd.api+json",
        },
        data=body,
        method="POST",
        opener=opener,
    )
    token = token_response.get("data", {}).get("id")
    if not isinstance(token, str) or not token:
        raise LaGuijarrosaBoardError("Eprinsa did not issue an anonymous public token")
    return token


def _iso_date(raw: Any) -> str | None:
    """Convert Eprinsa's documented Java-style English timestamp to YYYY-MM-DD."""
    if not isinstance(raw, str):
        return None
    match = re.search(r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+(\w{3})\s+(\d{1,2})\s+\d{2}:\d{2}:\d{2}\s+(?:CET|CEST)\s+(\d{4})\b", raw)
    if not match:
        return None
    try:
        return date(int(match.group(3)), MONTHS[match.group(1)], int(match.group(2))).isoformat()
    except (ValueError, KeyError):
        return None


def _attachment_names(payload: dict[str, Any]) -> list[dict[str, str]]:
    included = {
        str(item.get("id")): str((item.get("attributes") or {}).get("documento") or "")
        for item in payload.get("included", [])
        if isinstance(item, dict) and item.get("type") == "documentos"
    }
    out = []
    for row in payload.get("data", []) if isinstance(payload.get("data"), list) else []:
        if not isinstance(row, dict):
            continue
        relationships = row.get("relationships") or {}
        documents = (relationships.get("documentosAnuncio") or {}).get("data") or []
        for document in documents:
            if not isinstance(document, dict):
                continue
            name = included.get(str(document.get("id")))
            if name:
                out.append({"documento_id": str(document["id"]), "nombre": name})
    return out


def parse_page(payload: dict[str, Any], *, list_url: str, list_kind: str) -> list[dict[str, Any]]:
    """Parse one JSON:API page; no subject, category, or date filtering."""
    included = {
        str(item.get("id")): str((item.get("attributes") or {}).get("documento") or "")
        for item in payload.get("included", [])
        if isinstance(item, dict) and item.get("type") == "documentos"
    }
    records: list[dict[str, Any]] = []
    rows = payload.get("data")
    if not isinstance(rows, list):
        raise LaGuijarrosaBoardError(f"{list_url}: response has no announcement list")
    for row in rows:
        if not isinstance(row, dict):
            raise LaGuijarrosaBoardError(f"{list_url}: announcement row is not an object")
        attributes = row.get("attributes") or {}
        source_id = str(row.get("id") or "").strip()
        title = str(attributes.get("titulo") or "").strip()
        if not source_id or not title:
            raise LaGuijarrosaBoardError(f"{list_url}: announcement is missing its ID or title")
        detail_url = f"{BOARD_URL}/edicto/{urllib.parse.quote(source_id, safe='')}"
        relations = (row.get("relationships") or {}).get("documentosAnuncio") or {}
        document_refs = relations.get("data") or []
        attachments = []
        for ref in document_refs:
            if isinstance(ref, dict) and str(ref.get("id")) in included:
                document_id = str(ref["id"])
                attachments.append(
                    {
                        "documento_id": document_id,
                        "nombre": included[document_id],
                        "url": f"{OFVIRTUAL_ROOT}/documento/{urllib.parse.quote(document_id, safe='')}",
                    }
                )
        publication = _iso_date(attributes.get("fecha"))
        identity = f"eprinsa:{ENTITY_SCHEME}:anuncio:{source_id}"
        record: dict[str, Any] = {
            "id": "eprinsa-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
            "fuente": "eprinsa",
            "sede": ENTITY_SCHEME,
            "documento_id": source_id,
            "url": detail_url,
            "list_url": list_url,
            "listado": list_kind,
            "titulo": title,
            "descripcion": str(attributes.get("descripcion") or "").strip() or None,
            "emitido_por": str(attributes.get("emitidoPor") or "").strip() or None,
            "categoria": str(attributes.get("categoria") or "").strip() or None,
            "procedimiento": None,
            "fecha_publicacion": publication,
            "fecha_fin": None,
            "expediente": None,
            "adjuntos": attachments,
            "raw": {
                "attributes": attributes,
                "documentos": attachments,
            },
        }
        records.append(record)
    return records


def _page_url(list_kind: str, page: int, page_size: int) -> str:
    current = "S" if list_kind == "vigentes" else "N"
    query = urllib.parse.urlencode(
        {"pNumPag": page, "pTamanoPag": page_size, "pVigentes": current}
    )
    return f"{OFVIRTUAL_ROOT}/anuncios?{query}"


def read_public_board(
    board_url: str = BOARD_URL,
    *,
    opener: Callable[..., Any] = urllib.request.urlopen,
    page_size: int = PAGE_SIZE,
    max_pages: int = MAX_PAGES_PER_LIST,
) -> BoardResult:
    """Read current and expired public-board lists, walking every reported page."""
    if board_url.rstrip("/") != BOARD_URL:
        raise LaGuijarrosaBoardError(f"Unexpected La Guijarrosa board URL: {board_url}")
    token = _public_token(opener=opener)
    headers = {"Authorization": f"Bearer {token}"}
    records: dict[str, dict[str, Any]] = {}
    pages_visited = 0
    truncated = False
    for list_kind in ("vigentes", "caducados"):
        first_url = _page_url(list_kind, 1, page_size)
        try:
            first_payload = _json_request(first_url, headers=headers, opener=opener)
        except LaGuijarrosaBoardError:
            if list_kind == "vigentes":
                raise
            truncated = True
            break
        first_meta = first_payload.get("meta") or {}
        try:
            total = int(first_meta["totalCount"])
        except (KeyError, TypeError, ValueError):
            if list_kind == "vigentes":
                raise LaGuijarrosaBoardError(f"{first_url}: response does not confirm list size")
            truncated = True
            break
        pages_needed = max(1, (total + page_size - 1) // page_size)
        if pages_needed > max_pages:
            truncated = True
        pages_to_read = min(pages_needed, max_pages)
        list_rows_seen = 0
        for page in range(1, pages_to_read + 1):
            url = first_url if page == 1 else _page_url(list_kind, page, page_size)
            try:
                payload = first_payload if page == 1 else _json_request(url, headers=headers, opener=opener)
            except LaGuijarrosaBoardError:
                truncated = True
                break
            pages_visited += 1
            try:
                page_rows = parse_page(payload, list_url=first_url, list_kind=list_kind)
            except LaGuijarrosaBoardError:
                if list_kind == "vigentes" and page == 1:
                    raise
                truncated = True
                break
            list_rows_seen += len(page_rows)
            for record in page_rows:
                records.setdefault(record["id"], record)
            if page < pages_needed and not page_rows:
                truncated = True
                break
        if list_rows_seen != total:
            truncated = True
    return BoardResult(
        board_url=board_url,
        anuncios=list(records.values()),
        clicks=max(0, pages_visited - 2),
        truncated=truncated,
    )


class LaGuijarrosaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_public_board(board_url)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {
            "status": "disabled",
            "rows": 0,
            "reason": "No current municipal planning publication feed verified; historic plan files do not establish an updateable projects feed",
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
