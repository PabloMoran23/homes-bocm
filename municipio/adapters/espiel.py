"""Espiel's public EPRINSA notice board and its expired-notice archive."""
from __future__ import annotations

import base64
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.eprinsa.es/espiel/tablon-de-edictos"
ENTITY_URL = "https://apis.dipucordoba.es/apigeneral_node/entities/espiel"
TOKEN_API = "https://apis.dipucordoba.es/apitokenv3"
API_BASE = "https://espiel-ofvirtual.e-admin.es/apisolicitador/secureApp/tablon"
PAGE_SIZE = 50
MAX_PAGES = 100
MONTHS = {name: n for n, name in enumerate(
    ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1
)}
DATE_RE = re.compile(r"\b[A-Z][a-z]{2} ([A-Z][a-z]{2}) (\d{1,2}) \d{2}:\d{2}:\d{2} [A-Z]{2,5} (\d{4})\b")


def _read_json(url: str, *, headers: dict[str, str] | None = None, timeout: int = 30) -> Any:
    request = Request(url, headers={"User-Agent": "homes-municipio-espiel/1.0", **(headers or {})})
    with urlopen(request, timeout=timeout) as response:
        raw = response.read(5_000_001)
        if len(raw) > 5_000_000:
            raise ValueError(f"Espiel API response exceeds size limit: {url}")
        return json.loads(raw.decode("utf-8"))


def _publication_date(value: str | None) -> str | None:
    match = DATE_RE.search(value or "")
    if not match or match.group(1) not in MONTHS:
        return None
    try:
        return date(int(match.group(3)), MONTHS[match.group(1)], int(match.group(2))).isoformat()
    except ValueError:
        return None


def _records(payload: dict[str, Any], page_url: str, archived: bool) -> list[dict[str, Any]]:
    included = {str(item.get("id")): item for item in payload.get("included", [])
                if item.get("type") == "documentos"}
    rows = []
    for item in payload.get("data", []):
        attrs = item.get("attributes") or {}
        source_id = str(item.get("id") or "").strip()
        if not source_id:
            continue
        files = []
        relationships = (item.get("relationships") or {}).get("documentosAnuncio") or {}
        for doc in relationships.get("data") or []:
            doc_id = str(doc.get("id") or "")
            meta = included.get(doc_id)
            if not meta:
                continue
            filename = str((meta.get("attributes") or {}).get("documento") or "").strip()
            if filename:
                files.append({
                    "id": doc_id,
                    "nombre": filename,
                    "url": f"{API_BASE}/documento/{doc_id}",
                })
        detail_url = f"{BOARD_URL}/edicto/{source_id}"
        rows.append({
            "id": f"espiel-edict-{source_id}",
            "fuente": "eprinsa_espiel",
            "sede": "sede.eprinsa.es/espiel",
            "documento_id": source_id,
            "url": detail_url,
            "source_url": detail_url,
            "list_url": page_url,
            "titulo": str(attrs.get("titulo") or "").strip(),
            "descripcion": str(attrs.get("descripcion") or "").strip(),
            "organismo_emisor": str(attrs.get("emitidoPor") or "").strip() or None,
            "categoria": str(attrs.get("categoria") or "").strip() or None,
            "categoria_original": str(attrs.get("categoria") or "").strip() or None,
            "fecha_publicacion": _publication_date(attrs.get("fecha")),
            "fecha_fin": None,
            "documentos": files,
            "url_documento": files[0]["url"] if files else None,
            "archivo": archived,
        })
    return rows


class EspielAyuntamientoAdapter(AyuntamientoAdapter):
    """Read Espiel's full current and archived municipal edict lists."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://espiel.es")

    def _anonymous_token(self) -> str:
        headers = {
            "Origin": "https://sede.eprinsa.es",
            "Referer": BOARD_URL,
            "Accept": "application/vnd.api+json",
        }
        entity = _read_json(ENTITY_URL, headers=headers)
        scheme = entity["data"]["attributes"]["scheme"]
        app_data = {"app": "sede", "entity": scheme, "token-data": None}
        encoded = base64.b64encode(json.dumps(app_data, separators=(",", ":")).encode()).decode()
        hash_payload = _read_json(f"{TOKEN_API}/create-hash?data={encoded}", headers=headers)
        digest = hash_payload["data"]["attributes"]["hash"]
        payload = {"data": {"type": "token", "attributes": {**app_data, "hash": digest}}}
        request = Request(
            f"{TOKEN_API}/api/sessions?jsonapi=1",
            data=json.dumps(payload).encode(),
            headers={**headers, "Content-Type": "application/vnd.api+json"},
            method="POST",
        )
        with urlopen(request, timeout=30) as response:
            token_payload = json.loads(response.read(1_000_001).decode("utf-8"))
        return str(token_payload["data"]["id"])

    def read_anuncios(self, board_url: str) -> BoardResult:
        token = self._anonymous_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "entity": "espiel",
            "Accept": "application/json",
            "Origin": "https://sede.eprinsa.es",
            "Referer": board_url,
        }
        found: dict[str, dict[str, Any]] = {}
        requests_made = 0
        truncated = False
        for state, archived in (("S", False), ("N", True)):
            total: int | None = None
            page = 1
            seen_pages: set[tuple[str, ...]] = set()
            while page <= MAX_PAGES:
                query = urlencode({"pNumPag": page, "pTamanoPag": PAGE_SIZE, "pVigentes": state})
                page_url = f"{API_BASE}/anuncios?{query}"
                try:
                    payload = _read_json(page_url, headers=headers)
                except Exception:
                    if requests_made == 0:
                        raise
                    truncated = True
                    break
                requests_made += 1
                data = payload.get("data")
                if not isinstance(data, list) or not isinstance(payload.get("meta", {}).get("totalCount"), int):
                    truncated = True
                    break
                total = payload["meta"]["totalCount"]
                ids = tuple(str(row.get("id") or "") for row in data)
                if not ids and total:
                    truncated = True
                    break
                if ids in seen_pages:
                    truncated = True
                    break
                seen_pages.add(ids)
                for row in _records(payload, page_url, archived):
                    found.setdefault(row["id"], row)
                if len(seen_pages) * PAGE_SIZE >= total or not data:
                    break
                page += 1
            else:
                truncated = True
                continue
            if total is not None and len(seen_pages) < (total + PAGE_SIZE - 1) // PAGE_SIZE:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(found.values()), clicks=requests_made, truncated=truncated)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "Espiel provides no verified current planning publication feed"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
