"""Public notice board reader for the Ayuntamiento de Aia."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Callable
from urllib.parse import unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://www.aia.eus/es/iragarki-taula"
_UUID = re.compile(r"/([0-9a-f]{8}-[0-9a-f-]{27,})/?(?:\?|$)", re.I)
_NEXT = {"siguiente", "next", "hurrengoa", "urrengoa"}


def _stable_document_key(url: str, title: str) -> str:
    match = _UUID.search(url)
    identity = match.group(1).lower() if match else url.split("?", 1)[0]
    if not identity:
        identity = title.casefold()
    return "aia-anuncio-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]


def parse_notice_page(page: str, page_url: str = BOARD_URL) -> tuple[list[dict], str | None, bool]:
    """Return notice records, the next page URL, and whether this is a board page."""
    soup = BeautifulSoup(page, "html.parser")
    page_title = soup.title.get_text(" ", strip=True).casefold() if soup.title else ""
    is_board = "tablón de anuncios" in page_title or any(
        "tablón de anuncios" in title.get_text(" ", strip=True).casefold()
        for title in soup.select("h1, h2")
    )
    content = soup.select_one("#content") or soup.select_one("main") or soup
    records: dict[str, dict] = {}
    for anchor in content.select('a[href*="/documents/"]'):
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        document_url = urljoin(page_url, anchor["href"])
        if urlparse(document_url).scheme not in {"http", "https"}:
            continue
        if urlparse(document_url).hostname != urlparse(page_url).hostname:
            continue
        key = _stable_document_key(document_url, title)
        parts = urlparse(document_url).path.rstrip("/").split("/")
        match = re.fullmatch(r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", parts[-1], re.I) if parts else None
        filename = unquote(parts[-2] if match and len(parts) > 1 else parts[-1]).replace("+", " ")
        rec = {
            "id": key,
            "fuente": "aia_tabon_municipal",
            "sede": "www.aia.eus",
            "url": document_url,
            "source_url": page_url,
            "titulo": title,
            "categoria": "Tablón de anuncios",
            "procedimiento": None,
            "expediente": None,
            "descripcion": None,
            "fecha_publicacion": None,
            "fecha_fin": None,
            "archivo": filename,
            "adjuntos": [{"titulo": filename, "url": document_url}],
        }
        records.setdefault(key, rec)

    next_url = None
    for anchor in content.select("a[href]"):
        label = " ".join(anchor.get_text(" ", strip=True).casefold().split())
        rel = {str(value).casefold() for value in (anchor.get("rel") or [])}
        if label not in _NEXT and "next" not in rel:
            continue
        candidate = urljoin(page_url, anchor["href"])
        if urlparse(candidate).hostname == urlparse(BOARD_URL).hostname:
            next_url = candidate
            break
    return list(records.values()), next_url, is_board


def read_notice_board(
    board_url: str,
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = 50,
) -> BoardResult:
    """Read all reachable pages of Aia's public board, retaining partial rows."""
    if urlparse(board_url).hostname != urlparse(BOARD_URL).hostname:
        raise ValueError(f"Unexpected Aia board host: {board_url}")
    session = requests.Session()

    def get(url: str) -> str:
        if fetch is not None:
            return fetch(url)
        response = session.get(url, timeout=30, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
        response.raise_for_status()
        return response.text

    current = board_url
    seen_pages: set[str] = set()
    rows: dict[str, dict] = {}
    extra_pages = 0
    truncated = False
    while current:
        canonical = current.split("#", 1)[0]
        if canonical in seen_pages:
            truncated = True
            break
        seen_pages.add(canonical)
        try:
            page = get(current)
        except Exception:
            if not rows:
                raise
            truncated = True
            break
        page_rows, next_url, is_board = parse_notice_page(page, current)
        if not is_board:
            if not rows:
                raise ValueError(f"Response is not Aia's official notice board: {current}")
            truncated = True
            break
        for row in page_rows:
            rows.setdefault(row["id"], row)
        if not next_url:
            break
        if extra_pages >= max_pages - 1:
            truncated = True
            break
        if next_url.split("#", 1)[0] in seen_pages:
            truncated = True
            break
        extra_pages += 1
        current = next_url
    return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=extra_pages, truncated=truncated)


class AiaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_notice_board(board_url)

    @staticmethod
    def _write_empty(path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
