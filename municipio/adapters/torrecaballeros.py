"""Read Torrecaballeros' Gestiona board and official municipal news archive."""
from __future__ import annotations


import re
from html import unescape
from typing import Any, Callable
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_API = "https://torrecaballeros.net/wp-json/wp/v2/posts"
CATEGORIES_API = "https://torrecaballeros.net/wp-json/wp/v2/categories"
ARCHIVE_HOST = "torrecaballeros.net"
PAGE_SIZE = 100
MAX_ARCHIVE_PAGES = 100
USER_AGENT = "homes-municipio-anuncios/1.0"


def _plain(value: str) -> str:
    return re.sub(r"\s+", " ", BeautifulSoup(unescape(value or ""), "html.parser").get_text(" ", strip=True)).strip()


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    match = re.match(r"^(\d{4}-\d{2}-\d{2})", value)
    return match.group(1) if match else None


def parse_archive_page(posts: list[dict[str, Any]], categories: dict[int, str]) -> list[dict[str, Any]]:
    """Convert every WordPress post into an uncategorized-pending source record."""
    records = []
    for post in posts:
        link = str(post.get("link") or "")
        parsed = urlparse(link)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != ARCHIVE_HOST:
            continue
        post_id = post.get("id")
        if post_id is None:
            continue
        content = str((post.get("content") or {}).get("rendered") or "")
        soup = BeautifulSoup(content, "html.parser")
        attachments = []
        seen_attachments = set()
        for anchor in soup.select("a[href]"):
            href = anchor["href"].strip()
            if urlparse(href).scheme in {"http", "https"} and href not in seen_attachments:
                seen_attachments.add(href)
                attachments.append({"titulo": anchor.get_text(" ", strip=True), "url": href})
        category_names = [categories[cid] for cid in post.get("categories", []) if cid in categories]
        date = _iso(str(post.get("date") or ""))
        records.append({
            "id": f"torrecaballeros-web-{post_id}",
            "origen_publicacion": "web_municipal",
            "fuente_id": str(post_id),
            "url": link,
            "titulo": _plain(str((post.get("title") or {}).get("rendered") or "")),
            "fecha_publicacion": date,
            "categoria": ", ".join(category_names) if category_names else None,
            "descripcion": _plain(str((post.get("excerpt") or {}).get("rendered") or "")) or None,
            "adjuntos": attachments,
        })
    return records


def read_municipal_archive(
    *, fetch_page: Callable[[int], tuple[list[dict[str, Any]], int]] | None = None,
    page_size: int = PAGE_SIZE,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Read every page of the official WordPress archive; no topic/date filters."""
    if fetch_page is None:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})

        def fetch_page(page: int) -> tuple[list[dict[str, Any]], int]:
            response = session.get(ARCHIVE_API, params={"per_page": page_size, "page": page}, timeout=45)
            response.raise_for_status()
            return response.json(), int(response.headers.get("X-WP-TotalPages", "1"))

    records: dict[str, dict[str, Any]] = {}
    pages_visited = 0
    truncated = False
    try:
        first, total_pages = fetch_page(1)
        category_ids = sorted({int(i) for post in first for i in post.get("categories", [])})
        categories: dict[int, str] = {}
        if category_ids:
            response = requests.get(CATEGORIES_API, params={"per_page": 100}, timeout=45, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            categories = {int(row["id"]): _plain(str(row.get("name") or "")) for row in response.json()}
        for page in range(1, min(total_pages, max_pages) + 1):
            payload, reported_pages = (first, total_pages) if page == 1 else fetch_page(page)
            pages_visited += 1
            for row in parse_archive_page(payload, categories):
                records.setdefault(row["id"], row)
            if reported_pages != total_pages:
                total_pages = min(total_pages, reported_pages)
        truncated = total_pages > max_pages
    except Exception:
        truncated = True
    return BoardResult(
        board_url="https://torrecaballeros.net/blog/",
        anuncios=list(records.values()),
        clicks=pages_visited,
        truncated=truncated,
    )


class TorrecaballerosAyuntamientoAdapter(AyuntamientoAdapter):
    """No planning/licence feed is configured; announcements use two official sources."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        archive = read_municipal_archive()
        by_id = {row["id"]: row for row in board.anuncios}
        for row in archive.anuncios:
            by_id.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=board.clicks + archive.clicks,
            truncated=board.truncated or archive.truncated,
        )

    def _disabled(self, out_jsonl, reason: str) -> dict[str, Any]:
        from pathlib import Path
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl):
        return self._disabled(out_jsonl, "No verified complete public licence register")

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        return self._disabled(out_jsonl, "No verified current municipal planning feed")

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
