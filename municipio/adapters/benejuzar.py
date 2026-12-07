"""Benejúzar public notices: Gestiona board plus municipal archive page."""
from __future__ import annotations

import hashlib
import html
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.error import URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://benejuzar.es/administracion/bandos-y-ordenanzas/"
USER_AGENT = "homes-municipio-benejuzar/1.0"
MAX_ARCHIVE_PAGES = 40


class _ArchiveParser(HTMLParser):
    """Extract public PDF links and conventional WordPress next-page links."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str, str]] = []
        self.next_url: str | None = None
        self._anchor: dict[str, str] | None = None
        self._anchor_text: list[str] = []
        self._content_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {k: v or "" for k, v in attrs}
        if tag == "div":
            classes = attrs_dict.get("class", "").split()
            if self._content_depth:
                self._content_depth += 1
            elif "fw-text-box" in classes:
                self._content_depth = 1
        if tag == "a":
            self._anchor = attrs_dict
            self._anchor_text = []
            rel = attrs_dict.get("rel", "").lower().split()
            classes = attrs_dict.get("class", "").lower().split()
            if "next" in rel or ("next" in classes and "page-numbers" in classes):
                self.next_url = attrs_dict.get("href") or self.next_url

    def handle_data(self, data: str) -> None:
        if self._anchor is not None:
            self._anchor_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor is not None:
            href = self._anchor.get("href", "").strip()
            title = " ".join(" ".join(self._anchor_text).split())
            label = self._anchor.get("title") or self._anchor.get("aria-label", "")
            classes = self._anchor.get("class", "").lower().split()
            rel = self._anchor.get("rel", "").lower().split()
            if href and ("next" in rel or ("next" in classes and "page-numbers" in classes) or label.lower() in {"next", "siguiente", "older posts"}):
                self.next_url = href
            if self._content_depth and href.lower().split("?", 1)[0].endswith(".pdf"):
                self.links.append((href, title, label))
            self._anchor = None
            self._anchor_text = []
        if tag == "div" and self._content_depth:
            self._content_depth -= 1


def parse_archive_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    parsed = _ArchiveParser()
    parsed.feed(page)
    records: list[dict[str, Any]] = []
    for href, title, label in parsed.links:
        document_url = urljoin(page_url, html.unescape(href))
        title = re.sub(r"^\s*\|\s*", "", title or label).strip()
        if not title:
            title = urlparse(document_url).path.rsplit("/", 1)[-1]
            title = re.sub(r"\.(pdf)$", "", title, flags=re.I).replace("-", " ").replace("_", " ")
        records.append({
            "id": "benejuzar-archivo-" + hashlib.sha256(document_url.encode("utf-8")).hexdigest()[:24],
            "fuente": "archivo_municipal_bandos_ordenanzas",
            "fuente_registro": "archivo_municipal_bandos_ordenanzas",
            "url": ARCHIVE_URL,
            "titulo": html.unescape(title),
            "adjuntos": [document_url],
        })
    next_url = urljoin(page_url, html.unescape(parsed.next_url)) if parsed.next_url else None
    return records, next_url


def _fetch_page(url: str) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError(f"respuesta supera 2 MB: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


def read_archive(
    fetch: Callable[[str], str] = _fetch_page,
    *,
    start_url: str = ARCHIVE_URL,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read all pages offered by the municipal archive, stopping on gaps/loops."""
    rows: dict[str, dict[str, Any]] = {}
    seen_pages: set[str] = set()
    current: str | None = start_url
    pages = 0
    truncated = False
    while current and pages < max_pages:
        if current in seen_pages:
            truncated = True
            break
        seen_pages.add(current)
        try:
            body = fetch(current)
        except (OSError, URLError, ValueError):
            truncated = True
            break
        page_rows, next_url = parse_archive_page(body, current)
        pages += 1
        for row in page_rows:
            rows.setdefault(row["id"], row)
        current = next_url
    if current:
        truncated = True
    return list(rows.values()), pages, truncated


class BenejuzarAyuntamientoAdapter(AyuntamientoAdapter):
    """Gestiona notice reader plus the municipal bylaw/edict document archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://benejuzar.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        archive_rows, archive_pages, archive_truncated = read_archive()
        by_id = {row["id"]: row for row in board.anuncios}
        for row in archive_rows:
            by_id.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=board.clicks + max(archive_pages - 1, 0),
            truncated=board.truncated or archive_truncated,
        )

    # This municipality has no verified live project or licence feed. The methods
    # remain deterministic empty outputs so the shared portal contract is met.
    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified live planning-project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
