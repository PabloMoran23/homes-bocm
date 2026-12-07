"""Paradela public notices from Gestiona and its municipal selection archive."""
from __future__ import annotations

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SELECTION_ARCHIVE = "https://www.paradela.es/gl/procesos-de-selecci%C3%B3n"
_DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{2,4})(?!\d)")
_ISO_DATE = re.compile(r"(?<!\d)(\d{1,2})[-.](\d{1,2})[-.](\d{4})(?!\d)")
_MAX_ARCHIVE_PAGES = 30


class _PageLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str, str]] = []
        self._href: str | None = None
        self._rel = ""
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            attrs_map = dict(attrs)
            self._href = attrs_map.get("href") or ""
            self._rel = attrs_map.get("rel") or ""
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join("".join(self._text).split()), self._rel))
            self._href = None
            self._text = []


def _iso_date(text: str) -> str | None:
    match = _DATE.search(text)
    if match:
        day, month, year = (int(value) for value in match.groups())
        if year < 100:
            year += 2000 if year < 70 else 1900
    else:
        match = _ISO_DATE.search(text)
        if not match:
            return None
        day, month, year = (int(value) for value in match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _archive_rows(page_html: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    parser = _PageLinks()
    parser.feed(page_html)
    host = urlparse(SELECTION_ARCHIVE).hostname
    rows: dict[str, dict[str, Any]] = {}
    pages: list[str] = []
    for href, label, rel in parser.links:
        absolute = urljoin(page_url, href)
        parsed = urlparse(absolute)
        if parsed.hostname == host and re.search(r"(?:^|&)page=\d+", parsed.query):
            pages.append(absolute)
        if parsed.hostname != host or "/sites/default/files/" not in parsed.path:
            continue
        if not parsed.path.lower().endswith((".pdf", ".doc", ".docx", ".odt")):
            continue
        canonical = absolute.split("#", 1)[0]
        if canonical in rows:
            continue
        title = label or Path(parsed.path).name
        published = _iso_date(label)
        rows[canonical] = {
            "id": "paradela-web-" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:20],
            "fuente": "web_municipal",
            "url": canonical,
            "url_pagina": page_url,
            "titulo": title,
            "fecha_publicacion": published,
            "categoria": "Procesos de selección",
            "adjuntos": [{"titulo": title, "url": canonical}],
        }
    return list(rows.values()), pages


def read_selection_archive(
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = _MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Read all pages and attached public documents in the selection archive."""
    if fetch is None:
        def fetch(url: str) -> str:
            request = Request(url, headers={"User-Agent": "homes-municipio-paradela/1.0"})
            with urlopen(request, timeout=30) as response:
                body = response.read(4_000_001)
                if len(body) > 4_000_000:
                    raise ValueError(f"Oversized municipal archive page: {url}")
                return body.decode(response.headers.get_content_charset() or "utf-8")

    queue = [SELECTION_ARCHIVE]
    seen_pages: set[str] = set()
    records: dict[str, dict[str, Any]] = {}
    truncated = False
    while queue and len(seen_pages) < max_pages:
        page_url = queue.pop(0)
        if page_url in seen_pages:
            continue
        seen_pages.add(page_url)
        try:
            page = fetch(page_url)
        except Exception:  # retain captured pages and report partial archive
            truncated = True
            continue
        rows, linked_pages = _archive_rows(page, page_url)
        for row in rows:
            records.setdefault(row["url"], row)
        for linked_page in linked_pages:
            if linked_page not in seen_pages and linked_page not in queue:
                queue.append(linked_page)
    if queue:
        truncated = True
    return BoardResult(SELECTION_ARCHIVE, list(records.values()), max(0, len(seen_pages) - 1), truncated)


class ParadelaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipal notice board and its employment archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://paradela.sedelectronica.es")

    def read_anuncios(
        self,
        board_url: str,
        *,
        board_reader: Callable[..., BoardResult] = read_board,
        archive_reader: Callable[..., BoardResult] = read_selection_archive,
    ) -> BoardResult:
        # Gestiona remains read through the shared reader; the official municipal
        # site exposes a second public archive specifically for selection notices.
        board = board_reader(board_url)
        archive = archive_reader()
        by_url: dict[str, dict[str, Any]] = {}
        for row in [*board.anuncios, *archive.anuncios]:
            url = str(row.get("url") or "")
            if url and url in by_url:
                continue
            if url:
                by_url[url] = row
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_url.values()),
            clicks=board.clicks + archive.clicks,
            truncated=board.truncated or archive.truncated,
        )

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
