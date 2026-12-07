"""Capture public notice board entries and the official municipal news archive."""

from __future__ import annotations

import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


ARCHIVE_URL = "https://concellosarreaus.com/novas/"
WP_API_URL = "https://concellosarreaus.com/wp-json/wp/v2/posts"
DEFAULT_PAGE_SIZE = 100
MAX_PAGES = 100


class _ContentParser(HTMLParser):
    """Extract public attachment links and human-readable post text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[dict[str, str]] = []
        self._active: str | None = None
        self._text: list[str] = []
        self.text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            data = dict(attrs)
            href = data.get("href")
            if href:
                self._active = href
                self._text = []

    def handle_data(self, data: str) -> None:
        value = data.strip()
        if value:
            self.text_parts.append(value)
            if self._active is not None:
                self._text.append(value)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._active is not None:
            title = re.sub(r"\s+", " ", " ".join(self._text)).strip()
            self.links.append({"titulo": title, "url": self._active})
            self._active = None
            self._text = []


def _rendered(value: Any) -> str:
    if isinstance(value, dict):
        value = value.get("rendered", "")
    return str(value or "")


def _clean_text(value: str) -> str:
    parser = _ContentParser()
    parser.feed(value)
    return re.sub(r"\s+", " ", html.unescape(" ".join(parser.text_parts))).strip()


def parse_wp_post(post: dict[str, Any]) -> dict[str, Any] | None:
    """Map one unfiltered WordPress post into the shared announcement shape."""
    post_id = post.get("id")
    title = _clean_text(_rendered(post.get("title")))
    source_url = str(post.get("link") or "")
    if not post_id or not title or not source_url:
        return None
    canonical = source_url.split("#", 1)[0]
    content = _rendered(post.get("content"))
    parser = _ContentParser()
    parser.feed(content)
    attachments: dict[str, dict[str, str]] = {}
    for link in parser.links:
        absolute = urljoin(canonical, html.unescape(link["url"]))
        parsed = urlparse(absolute)
        if parsed.scheme not in {"http", "https"}:
            continue
        # Keep files and links embedded in the official post, as well as their
        # labels. The post remains the source URL for this publication.
        attachments.setdefault(absolute, {"titulo": link["titulo"], "url": absolute})
    terms = []
    embedded_terms = (post.get("_embedded") or {}).get("wp:term") or []
    for taxonomy_group in embedded_terms:
        for term in taxonomy_group:
            name = term.get("name")
            if name and name not in terms:
                terms.append(str(name))
    date = str(post.get("date") or "")
    date = date[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", date) else None
    excerpt = _clean_text(_rendered(post.get("excerpt")))
    description = excerpt or _clean_text(content)
    return {
        "id": f"sarreaus-wp-{post_id}",
        "origen_fuente": "web_municipal",
        "url": canonical,
        "titulo": title,
        "fecha_publicacion": date,
        "categoria": ", ".join(terms) if terms else None,
        "descripcion": description or None,
        "procedimiento": None,
        "adjuntos": list(attachments.values()),
        "expediente": None,
    }


def fetch_wp_posts(
    fetch_page: Callable[[int], tuple[list[dict[str, Any]], int | None]],
    *,
    max_pages: int = MAX_PAGES,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read the API's paged complete archive; return rows, pages, truncation."""
    by_id: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    expected_pages: int | None = None
    for page in range(1, max_pages + 1):
        try:
            posts, total_pages = fetch_page(page)
        except Exception:  # noqa: BLE001 - preserve partial archive on a failed page
            truncated = True
            break
        pages += 1
        if total_pages is not None:
            expected_pages = total_pages
        for post in posts:
            row = parse_wp_post(post)
            if row:
                by_id.setdefault(row["id"], row)
        if expected_pages is not None:
            if page >= expected_pages:
                break
        elif not posts:
            break
    else:
        truncated = True
    if expected_pages is not None and pages < expected_pages:
        truncated = True
    return list(by_id.values()), pages, truncated


class SarreausAyuntamientoAdapter(AyuntamientoAdapter):
    """Official notices from Gestiona and all posts in the municipal archive."""

    MUNICIPAL_ARCHIVE = ARCHIVE_URL
    WP_API = WP_API_URL

    def _save_evidence(self, filename: str, content: bytes) -> None:
        target = self.config.get("capture_evidence_dir")
        if not target:
            return
        directory = Path(str(target))
        directory.mkdir(parents=True, exist_ok=True)
        (directory / filename).write_bytes(content)

    def _request_json(self, session: requests.Session, page: int) -> tuple[list[dict[str, Any]], int | None]:
        response = session.get(
            self.WP_API,
            params={"per_page": DEFAULT_PAGE_SIZE, "page": page, "_embed": "wp:term"},
            timeout=30,
        )
        response.raise_for_status()
        self._save_evidence(f"sarreaus-municipal-archive-page-{page}.json", response.content)
        total_pages = response.headers.get("X-WP-TotalPages")
        return response.json(), int(total_pages) if total_pages and total_pages.isdigit() else None

    def read_anuncios(self, board_url: str) -> BoardResult:
        anuncios: list[dict[str, Any]] = []
        failures = False
        clicks = 0
        evidence_session = requests.Session()
        evidence_session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-sarreaus/1.0")})
        for url, filename in (
            (board_url, "sarreaus-official-board.html"),
            (self.MUNICIPAL_ARCHIVE, "sarreaus-official-news-archive.html"),
        ):
            try:
                response = evidence_session.get(url, timeout=30)
                response.raise_for_status()
                self._save_evidence(filename, response.content)
            except requests.RequestException:
                # The actual readers below determine source completeness; this
                # extra request only preserves a human-readable source snapshot.
                pass
        try:
            board = read_board(board_url)
            anuncios.extend({**row, "origen_fuente": "gestiona"} for row in board.anuncios)
            clicks += board.clicks
            failures |= board.truncated
        except Exception:  # noqa: BLE001 - the mirror can still produce partial capture
            failures = True

        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-sarreaus/1.0")})
        rows, pages, archive_truncated = fetch_wp_posts(lambda page: self._request_json(session, page))
        anuncios.extend(rows)
        clicks += max(0, pages - 1)
        failures |= archive_truncated

        # Merge identical canonical listing URLs only. Reused attachments and
        # repeated titles can belong to distinct official notices.
        seen_urls: set[str] = set()
        unique: list[dict[str, Any]] = []
        for row in anuncios:
            url = str(row.get("url") or "").split("#", 1)[0]
            if url and url in seen_urls:
                continue
            if url:
                seen_urls.add(url)
            unique.append(row)
        return BoardResult(board_url=board_url, anuncios=unique, clicks=clicks, truncated=failures)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
