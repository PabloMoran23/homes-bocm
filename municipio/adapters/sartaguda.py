"""Sartaguda's Gestiona notice board and municipal notices archive."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = "https://sartaguda.sedelectronica.es/board/"
ARCHIVE = "https://sartaguda.net/avisos-municipales/"
UA = "homes-municipio-sartaguda/1.0"


def parse_archive_page(source_url: str, markup: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one official archive page, returning notices and its next page."""
    soup = BeautifulSoup(markup, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for card in soup.select(".vc_grid-item"):
        heading = card.select_one(".vc_gitem-post-data-source-post_title")
        link = card.select_one("a.vc_gitem-link[href]") or card.select_one("a[href*='sartaguda.net/']")
        if not heading or not link:
            continue
        title = heading.get_text(" ", strip=True)
        url = urljoin(source_url, link.get("href", ""))
        if not title or urlparse(url).hostname != "sartaguda.net":
            continue
        excerpt = card.select_one(".vc_gitem-post-data-source-post_excerpt")
        description = excerpt.get_text(" ", strip=True) if excerpt else None
        key = hashlib.sha256(url.split("#", 1)[0].encode()).hexdigest()[:20]
        rows[url] = {
            "id": f"sartaguda-web-{key}", "fuente": "web_municipal", "sede": "sartaguda.net",
            "url": url, "url_fuente": source_url, "titulo": title,
            **({"descripcion": description} if description else {}),
        }
    next_link = soup.select_one("a.next.page-numbers[href], a[rel='next'][href]")
    return list(rows.values()), urljoin(source_url, next_link["href"]) if next_link else None


def read_municipal_archive(url: str = ARCHIVE, *, fetch: Callable[[str], str] | None = None,
                           max_pages: int = 100) -> BoardResult:
    """Read all exposed archive pages; repeated pages and caps mark partial data."""
    if fetch is None:
        def fetch(page_url: str) -> str:
            req = Request(page_url, headers={"User-Agent": UA})
            with urlopen(req, timeout=40) as response:
                return response.read(8_000_001).decode(response.headers.get_content_charset() or "utf-8")
    by_id: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    page_url: str | None = url
    truncated = False
    pages = 0
    while page_url:
        canonical = page_url.split("#", 1)[0]
        if canonical in seen:
            truncated = True
            break
        seen.add(canonical)
        markup = fetch(canonical)
        if len(markup) > 8_000_000:
            truncated = True
            break
        rows, next_page = parse_archive_page(canonical, markup)
        for row in rows:
            by_id.setdefault(row["id"], row)
        pages += 1
        page_url = next_page
        if pages >= max_pages and page_url:
            truncated = True
            break
    return BoardResult(url, list(by_id.values()), max(0, pages - 1), truncated)


class SartagudaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url, delay_s=0.1, user_agent=UA)
        archive = read_municipal_archive()
        union = {row["id"]: row for row in board.anuncios}
        union.update({row["id"]: row for row in archive.anuncios})
        return BoardResult(board_url, list(union.values()), board.clicks + archive.clicks,
                           board.truncated or archive.truncated)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]: return self._empty(out_jsonl)
    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]: return self._empty(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]: return self._empty(out_jsonl)
    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]: return self._empty(out_jsonl)
