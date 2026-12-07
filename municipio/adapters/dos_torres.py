"""Read the complete current and archived Eprinsa notice board for Dos Torres."""
from __future__ import annotations

import base64
import re
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.eprinsa.es/dostorre/tablon-de-edictos"
TOKEN_HASH_URL = "https://apis.dipucordoba.es/apitokenv3/create-hash"
TOKEN_URL = "https://apis.dipucordoba.es/apitokenv3/api/sessions?jsonapi=1"
API_BASE = "https://dostorres-ofvirtual.e-admin.es/apisolicitador/secureApp/tablon"
PAGE_SIZE = 8  # Configuración oficial de la sede (eo-setup 120).
MAX_PAGES_PER_LIST = 500
_DATE = re.compile(r"^(\w{3}) ([A-Z][a-z]{2}) (\d{1,2}) (\d{2}:\d{2}:\d{2}) [A-Z]+ (\d{4})$")
_MONTHS = {m: n for n, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}


def _iso_date(value: str | None) -> str | None:
    """Convert the API's English Java Date string without guessing a timezone."""
    if not value:
        return None
    match = _DATE.match(value.strip())
    if not match:
        return None
    _, month, day, clock, year = match.groups()
    try:
        return datetime(int(year), _MONTHS[month], int(day), *map(int, clock.split(":"))).date().isoformat()
    except (KeyError, ValueError):
        try:
            return parsedate_to_datetime(value).date().isoformat()
        except (TypeError, ValueError, OverflowError):
            return None


def _token(session: requests.Session) -> str:
    """Obtain the same short-lived public read token used by the sede widget."""
    encoded = base64.b64encode(b'{"app":"sede","entity":"dostorres"}').decode("ascii")
    response = session.get(TOKEN_HASH_URL, params={"data": encoded}, timeout=30)
    response.raise_for_status()
    digest = response.json()["data"]["attributes"]["hash"]
    response = session.post(
        TOKEN_URL,
        headers={"entity": "dostorre", "Accept": "application/vnd.api+json"},
        json={"data": {"type": "token", "attributes": {"app": "sede", "entity": "dostorres", "hash": digest}}},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["data"]["id"]


def _record(item: dict[str, Any], document_names: dict[str, str], list_url: str) -> dict[str, Any]:
    attrs = item.get("attributes") or {}
    bulletin_id = str(item.get("id") or "")
    if not bulletin_id:
        raise ValueError("Anuncio sin identificador en API oficial")
    relationships = item.get("relationships") or {}
    docs = (relationships.get("documentosAnuncio") or {}).get("data") or []
    attachments = []
    for doc in docs:
        doc_id = str(doc.get("id") or "")
        if doc_id:
            attachment = {"documento_id": doc_id}
            if document_names.get(doc_id):
                attachment["titulo"] = document_names[doc_id]
            attachment["url"] = f"{API_BASE}/documento/{doc_id}"
            attachments.append(attachment)
    title = str(attrs.get("titulo") or "").strip()
    published = _iso_date(attrs.get("fecha"))
    detail_url = f"https://sede.eprinsa.es/dostorre/tablon-de-edictos/edicto/{bulletin_id}"
    # Prefix with the source identity and API record id; never derive identity from mutable text.
    return {
        "id": "dos-torres-eprinsa-edictos-" + bulletin_id,
        "fuente": "eprinsa_dos_torres",
        "sede": "dostorres",
        "documento_id": bulletin_id,
        "url": detail_url,
        "url_listado": list_url,
        "titulo": title,
        "descripcion": str(attrs.get("descripcion") or "").strip() or None,
        "categoria": str(attrs.get("categoria") or "").strip() or None,
        "emitido_por": str(attrs.get("emitidoPor") or "").strip() or None,
        "fecha_publicacion": published,
        "adjuntos": attachments,
    }


def _collect_pages(fetch_page, vigencia: str) -> tuple[dict[str, dict[str, Any]], int, bool]:
    """Follow every API page for one official status filter."""
    rows: dict[str, dict[str, Any]] = {}
    for page in range(1, MAX_PAGES_PER_LIST + 1):
        payload = fetch_page(page, vigencia)
        data = payload.get("data")
        if not isinstance(data, list):
            return rows, page, True
        list_url = (
            f"{API_BASE}/anuncios?pNumPag={page}&pTamanoPag={PAGE_SIZE}"
            f"&pVigentes={vigencia}"
        )
        doc_names = {
            str(doc.get("id")): str((doc.get("attributes") or {}).get("documento") or "")
            for doc in payload.get("included", []) if doc.get("type") == "documentos"
        }
        for item in data:
            rec = _record(item, doc_names, list_url)
            rows.setdefault(rec["id"], rec)
        raw_total = (payload.get("meta") or {}).get("totalCount")
        if raw_total is None:
            return rows, page, True
        try:
            total = int(raw_total)
        except (TypeError, ValueError):
            return rows, page, True
        if not data:
            return rows, page, bool(total > (page - 1) * PAGE_SIZE)
        if page * PAGE_SIZE >= total:
            return rows, page, False
    return rows, MAX_PAGES_PER_LIST, True


class DosTorresAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the official Eprinsa e-noticeboard and its archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://dostorres.es")

    @staticmethod
    def _disabled(out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No feed municipal fiable de proyectos ni licencias habilitado"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).scheme != "https" or urlparse(board_url).netloc != "sede.eprinsa.es":
            raise ValueError("board_url debe ser el tablón HTTPS oficial de Eprinsa")
        session = requests.Session()
        session.headers.update({
            "User-Agent": self.config.get("user_agent", "homes-municipio-dos-torres/1.0"),
            "Origin": "https://sede.eprinsa.es",
        })
        token = _token(session)
        api_headers = {"Authorization": f"Bearer {token}"}
        rows: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False
        for vigencia in ("S", "N"):
            def fetch_page(page: int, state: str) -> dict[str, Any]:
                list_url = f"{API_BASE}/anuncios?pNumPag={page}&pTamanoPag={PAGE_SIZE}&pVigentes={state}"
                try:
                    response = session.get(list_url, headers=api_headers, timeout=40)
                    response.raise_for_status()
                    return response.json()
                except (requests.RequestException, ValueError) as exc:
                    raise RuntimeError(f"No se pudo leer la lista {state}, página {page}: {exc}") from exc

            try:
                found, visited, failed = _collect_pages(fetch_page, vigencia)
            except RuntimeError as exc:
                if not rows:
                    raise
                truncated = True
                break
            pages_visited += visited
            truncated = truncated or failed
            for key, rec in found.items():
                rows.setdefault(key, rec)
        return BoardResult(
            board_url=board_url,
            anuncios=list(rows.values()),
            clicks=max(0, pages_visited - 2),
            truncated=truncated,
        )

