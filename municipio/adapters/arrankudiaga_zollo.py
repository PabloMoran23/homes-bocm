"""Public municipal notice archives hosted on the Arrankudiaga-Zollo site."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BASE_URL = "https://www.arrankudiaga-zollo.eus"
BOARD_URL = BASE_URL + "/TablonDocumentos/Forms/AllItems.aspx"
LISTS = ("TablonDocumentos", "TablonFicheros")
PAGE_SIZE = 50
MAX_PAGES_PER_LIST = 100
USER_AGENT = "homes-municipio-arrankudiaga-zollo/1.0"


def _iso_day(value: Any) -> str | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return None


def _response_rows(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], str | None]:
    """Accept SharePoint's verbose or no-metadata JSON response forms."""
    data = payload.get("d", payload)
    if not isinstance(data, dict):
        raise ValueError("SharePoint response has no collection")
    rows = data.get("results", data.get("value"))
    if not isinstance(rows, list):
        raise ValueError("SharePoint response has no result rows")
    next_url = data.get("__next") or payload.get("@odata.nextLink") or data.get("@odata.nextLink")
    return rows, next_url


def _record(item: dict[str, Any], list_name: str) -> dict[str, Any] | None:
    file = item.get("File") or {}
    title = str(item.get("Title") or file.get("Title") or "").strip()
    path = file.get("ServerRelativeUrl")
    if not title or not path:
        return None
    url = urljoin(BASE_URL, str(path))
    if urlparse(url).hostname != urlparse(BASE_URL).hostname:
        return None
    created = _iso_day(item.get("Created") or file.get("TimeCreated"))
    modified = _iso_day(item.get("Modified") or file.get("TimeLastModified"))
    unique_id = str(file.get("UniqueId") or item.get("GUID") or item.get("Id") or "")
    filename = str(file.get("Name") or path.rsplit("/", 1)[-1])
    # SharePoint exposes overlapping document and file libraries. Matching
    # title, creation date and filename identifies mirrored copies without
    # dropping separately named notices or their attachments.
    identity = "|".join((title.casefold(), created or "", filename.casefold()))
    stable_id = "arrankudiaga-zollo-aviso-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
    return {
        "id": stable_id,
        "fuente": "tablón municipal SharePoint",
        "sede": urlparse(BASE_URL).hostname,
        "documento_id": unique_id or None,
        "url": url,
        "url_lista": BOARD_URL,
        "titulo": title,
        "titulo_euskera": item.get("TituloEuskera") or None,
        "fecha_registro": created,
        "fecha_modificacion": modified,
        "expediente": None,
        "categoria": None,
        "procedimiento": None,
        "descripcion": None,
        "documentos": [{"titulo": title, "url": url}],
        "listas_origen": [list_name],
    }


def parse_items(items: list[dict[str, Any]], list_name: str) -> list[dict[str, Any]]:
    """Parse one SharePoint page, retaining every titled file with a URL."""
    return [record for item in items if (record := _record(item, list_name)) is not None]


class ArrankudiagaZolloAyuntamientoAdapter(AyuntamientoAdapter):
    """Reader for the publicly exposed municipal board and file mirror."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or BASE_URL)

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {
            "Accept": "application/json;odata=verbose",
            "User-Agent": self.config.get("user_agent", USER_AGENT),
        }
        found: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        api_base = BASE_URL + "/_api/web/lists/getbytitle"

        for list_name in LISTS:
            url = f"{api_base}('{list_name}')/items?$top={PAGE_SIZE}&$orderby=ID%20asc&$expand=File"
            seen: set[str] = set()
            page_number = 0
            while url:
                if url in seen or page_number >= MAX_PAGES_PER_LIST:
                    truncated = True
                    break
                seen.add(url)
                try:
                    response = session.get(url, headers=headers, timeout=30)
                    if urlparse(response.url).hostname != urlparse(BASE_URL).hostname:
                        raise ValueError("SharePoint redirected outside the official municipal host")
                    response.raise_for_status()
                    rows, next_url = _response_rows(response.json())
                except (OSError, requests.RequestException, ValueError, json.JSONDecodeError):
                    truncated = True
                    break
                page_number += 1
                pages += 1
                for record in parse_items(rows, list_name):
                    current = found.get(record["id"])
                    if current is None:
                        found[record["id"]] = record
                    else:
                        current["listas_origen"] = sorted(set(current["listas_origen"] + record["listas_origen"]))
                        known = {doc["url"] for doc in current["documentos"]}
                        current["documentos"].extend(doc for doc in record["documentos"] if doc["url"] not in known)
                if next_url:
                    resolved = urljoin(BASE_URL, str(next_url))
                    if urlparse(resolved).hostname != urlparse(BASE_URL).hostname:
                        truncated = True
                        break
                    url = resolved
                else:
                    url = ""

        # clicks counts continuation requests, matching the shared BoardResult
        # contract; one first-page request is made for each municipal list.
        return BoardResult(
            board_url=board_url,
            anuncios=list(found.values()),
            clicks=max(0, pages - len(LISTS)),
            truncated=truncated,
        )

    # No reliable project-level feed is available. These methods keep the
    # adapter contract complete while the manifest disables those pipelines.
    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable public project or licence register"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
