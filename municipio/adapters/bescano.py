"""Public Bescanó notice archive adapter.

The municipal site publishes a current archive of municipal BOP Girona notices.
Its separately linked AOC e-TAULER is a JavaScript application; see RESEARCH.md.
"""
from __future__ import annotations

import hashlib
import html
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ARCHIVE_URL = "https://bescano.cat/lajuntament/dades-generals-ajuntament/edictes/"
MAX_PAGES = 20


class _ArchiveParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.items: list[dict[str, str]] = []
        self.next_url: str | None = None
        self._item: dict[str, str] | None = None
        self._field: str | None = None
        self._parts: list[str] = []
        self._link = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        if tag == "div" and "hungryfeed_item" in classes:
            self._item = {}
        if self._item is not None and tag == "a":
            self._link = attrs.get("href") or ""
        if self._item is not None and tag == "div":
            if "hungryfeed_item_title" in classes:
                self._field = "title"
            elif "hungryfeed_item_description" in classes:
                self._field = "description"
        rel = (attrs.get("rel") or "").lower().split()
        if tag == "a" and "next" in rel:
            self.next_url = attrs.get("href")

    def handle_data(self, data: str) -> None:
        if self._field:
            self._parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "div" and self._field and self._item is not None:
            text = " ".join("".join(self._parts).split())
            self._item[self._field] = html.unescape(text)
            if self._field == "title" and self._link:
                self._item["url"] = self._link
            self._field, self._parts = None, []
        if tag == "div" and self._item is not None and self._item.get("title") and self._item.get("description"):
            self.items.append(self._item)
            self._item = None


def parse_archive_page(document: str, page_url: str) -> tuple[list[dict[str, str]], str | None]:
    parser = _ArchiveParser()
    parser.feed(document)
    for row in parser.items:
        row["url"] = urljoin(page_url, row.get("url", ""))
    if parser.next_url:
        parser.next_url = urljoin(page_url, parser.next_url)
    return parser.items, parser.next_url


def _record(row: dict[str, str]) -> dict[str, Any]:
    url = row["url"]
    description = row.get("description", "")
    file_match = re.search(r"Edicte:\s*([\w/-]+)", description, re.I)
    return {
        "id": "bescano-bop-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:20],
        "fuente": "bop_girona_municipal",
        "url": url,
        "titulo": row["title"],
        "fecha_publicacion": None,
        "fecha_fin": None,
        "expediente": file_match.group(1) if file_match else None,
        "descripcion": description,
        "categoria": None,
        "procedimiento": None,
        "adjuntos": [url],
    }


class BescanoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://bescano.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        fetch: Callable[[str], str] = self.config.get("fetch_text") or self._fetch_text
        # The official board itself is the configured entry point. Its public
        # SPA response contains no server-rendered records, so capture the
        # municipal site's linked BOP archive mirror as a supplemental source.
        current = ARCHIVE_URL
        visited: set[str] = set()
        by_id: dict[str, dict[str, Any]] = {}
        pages = 0
        while current and pages < MAX_PAGES:
            if current in visited:
                break
            visited.add(current)
            try:
                document = fetch(current)
            except Exception:
                break
            rows, next_url = parse_archive_page(document, current)
            pages += 1
            for row in rows:
                # This is a municipal archive mirror. Exclude third-party notices
                # that appear in the same feed; do not filter Bescanó by subject.
                if "AJUNTAMENT DE BESCANÓ" not in row.get("title", "").upper():
                    continue
                rec = _record(row)
                by_id.setdefault(rec["id"], rec)
            if next_url and next_url in visited:
                break
            current = next_url
        # The municipal e-TAULER is a distinct source and remains a coverage gap:
        # this archive mirror alone cannot establish that the formal board is complete.
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, pages - 1), truncated=True)

    @staticmethod
    def _fetch_text(url: str) -> str:
        request = Request(url, headers={"User-Agent": "homes-municipio-bescano/1.0"})
        with urlopen(request, timeout=30) as response:
            payload = response.read(2_000_001)
            if len(payload) > 2_000_000:
                raise ValueError("Bescanó archive page exceeds 2 MB")
            return payload.decode(response.headers.get_content_charset() or "utf-8", "replace")

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No stable, complete municipal planning feed verified")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
