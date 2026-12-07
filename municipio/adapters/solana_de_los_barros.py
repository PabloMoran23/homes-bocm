"""Adapter municipal de Solana de los Barros.

La captura de anuncios usa el lector común Gestiona; no aplica filtros por
categoría, asunto ni fecha.
"""

from __future__ import annotations

import hashlib
import html
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_ARCHIVE = "https://solanadelosbarros.com/categoria/tablon-de-anuncios/"
MUNICIPAL_ARCHIVES = (
    MUNICIPAL_ARCHIVE,
    "https://solanadelosbarros.com/categoria/anuncios/",
)
_ARTICLE = re.compile(r"<article\b([^>]*)>(.*?)</article\s*>", re.I | re.S)
_TITLE = re.compile(
    r'<h[1-6][^>]*class="[^"]*entry-title[^\"]*"[^>]*>\s*'
    r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', re.I | re.S
)
_PUBLISHED = re.compile(r'class="updated rich-snippet-hidden"[^>]*>([^<]+)', re.I)
_CATEGORY = re.compile(r'<a[^>]+rel="category tag"[^>]*>(.*?)</a>', re.I | re.S)
_EXCERPT = re.compile(r'<div class="fusion-post-content-container">(.*?)</div>', re.I | re.S)
_NEXT = re.compile(r'<a[^>]+class="[^"]*next[^\"]*"[^>]+href="([^"]+)"', re.I)
_TAG = re.compile(r"<[^>]+>")
_MAX_ARCHIVE_PAGES = 100


def _plain(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(_TAG.sub(" ", fragment))).strip()


def parse_archive_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one official WordPress archive page, preserving its source labels."""
    records: list[dict[str, Any]] = []
    for match in _ARTICLE.finditer(page):
        attrs, body = match.groups()
        post_id_match = re.search(r'\bid="post-(\d+)"', attrs)
        title_match = _TITLE.search(body)
        if not title_match:
            continue
        source_url = urljoin(page_url, html.unescape(title_match.group(1)))
        title = _plain(title_match.group(2))
        published_match = _PUBLISHED.search(body)
        date_text = published_match.group(1).strip() if published_match else ""
        date_match = re.match(r"(\d{4}-\d{2}-\d{2})", date_text)
        categories = [_plain(value) for value in _CATEGORY.findall(body)]
        excerpt_match = _EXCERPT.search(body)
        excerpt = _plain(excerpt_match.group(1)) if excerpt_match else ""
        identity = post_id_match.group(1) if post_id_match else source_url
        record: dict[str, Any] = {
            "id": "solana-webtablon-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "fuente": "web_municipal_tablon",
            "sede": "solanadelosbarros.com",
            "documento_id": identity,
            "url": source_url,
            "titulo": title,
            "categoria": ", ".join(categories) if categories else None,
            "descripcion": excerpt or None,
            "adjuntos": [],
        }
        if date_match:
            record["fecha_publicacion"] = date_match.group(1)
        records.append(record)
    next_match = _NEXT.search(page)
    return records, urljoin(page_url, html.unescape(next_match.group(1))) if next_match else None


def _fetch_archive(url: str) -> str:
    request = Request(url, headers={"User-Agent": "homes-municipio-solana-de-los-barros/1.0"})
    with urlopen(request, timeout=45) as response:
        return response.read().decode("utf-8", "replace")


def read_municipal_archive(
    archive_url: str = MUNICIPAL_ARCHIVE,
    *,
    fetch=_fetch_archive,
    max_pages: int = _MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Read every page in the municipality's dedicated official board archive."""
    rows: dict[str, dict[str, Any]] = {}
    current: str | None = archive_url
    visited: set[str] = set()
    pages = 0
    truncated = False
    while current:
        if current in visited or pages >= max_pages:
            truncated = True
            break
        visited.add(current)
        try:
            page = fetch(current)
        except Exception:
            truncated = True
            break
        page_rows, next_url = parse_archive_page(page, current)
        if not page_rows and not _ARTICLE.search(page):
            truncated = True
            break
        for row in page_rows:
            rows.setdefault(row["id"], row)
        pages += 1
        if next_url in visited:
            truncated = True
            break
        current = next_url
    return BoardResult(
        board_url=archive_url,
        anuncios=list(rows.values()),
        clicks=max(0, pages - 1),
        truncated=truncated,
    )


def read_municipal_archives(
    archive_urls: tuple[str, ...] = MUNICIPAL_ARCHIVES,
    *,
    fetch=_fetch_archive,
    max_pages: int = _MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Union the official Tablón and Anuncios WordPress archive categories."""
    rows: dict[str, dict[str, Any]] = {}
    clicks = 0
    truncated = False
    for archive_url in archive_urls:
        result = read_municipal_archive(archive_url, fetch=fetch, max_pages=max_pages)
        rows.update({row["id"]: row for row in result.anuncios})
        clicks += result.clicks
        truncated = truncated or result.truncated
    return BoardResult(
        board_url=archive_urls[0] if archive_urls else MUNICIPAL_ARCHIVE,
        anuncios=list(rows.values()),
        clicks=clicks,
        truncated=truncated,
    )


class SolanaDeLosBarrosAdapter(AyuntamientoAdapter):
    """Acceso al tablón público Gestiona del municipio."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
            user_agent=str(self.config.get("user_agent") or "homes-municipio-anuncios/1.0"),
        )
        archive = read_municipal_archives()
        combined = {row["id"]: row for row in board.anuncios}
        combined.update({row["id"]: row for row in archive.anuncios})
        return BoardResult(
            board_url=board_url,
            anuncios=list(combined.values()),
            clicks=board.clicks + archive.clicks,
            truncated=board.truncated or archive.truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("No hay fuente municipal verificada de licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("No hay fuente municipal verificada de licencias")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("No hay feed municipal fiable de planeamiento")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("No hay feed municipal fiable de planeamiento")
