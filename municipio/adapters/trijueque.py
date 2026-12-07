"""Readers for Trijueque's official Gestiona board and municipal Tablón archive."""

from __future__ import annotations

import hashlib
import re
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board
from municipio.http import fetch_text

ARCHIVE_URL = "https://trijueque.es/index.php?id=10&view=category"
ARCHIVE_HOST = "trijueque.es"
_ARTICLE_ID = re.compile(r"(?:^|&)id=(\d+)(?::[^&]*)?(?:&|$)")
_DATE = re.compile(r"^(\d{1,2})\.([A-Za-zÁÉÍÓÚáéíóú]{3})\.(\d{4})$")
_MONTHS = {
    "ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
    "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12,
}


def _article_id(url: str) -> str | None:
    query = urlparse(url).query
    match = _ARTICLE_ID.search(query)
    return match.group(1) if match else None


def parse_archive_page(page: str, page_url: str = ARCHIVE_URL) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse one official Tablón archive listing page and its offered pagination."""
    soup = BeautifulSoup(page, "html.parser")
    articles: dict[str, dict[str, Any]] = {}
    for anchor in soup.select('a[href*="view=article"][href*="catid=10"]'):
        url = urljoin(page_url, anchor["href"])
        if urlparse(url).hostname != ARCHIVE_HOST:
            continue
        article_id = _article_id(url)
        title = anchor.get_text(" ", strip=True)
        if article_id and title:
            articles.setdefault(article_id, {
                "documento_id": article_id,
                "titulo": title,
                "url": url,
                "fuente": "trijueque_web_tablon",
                "sede": ARCHIVE_HOST,
                "categoria": "Tablón",
            })

    next_pages: list[str] = []
    for anchor in soup.select(".pagination a[href], .pagination-list a[href], nav.pagination a[href]"):
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        if parsed.hostname == ARCHIVE_HOST and query.get("view") == ["category"] and query.get("id") == ["10"]:
            if url != page_url and url not in next_pages:
                next_pages.append(url)
    return list(articles.values()), next_pages


def _date_iso(value: str) -> str | None:
    match = _DATE.match(value.strip())
    if not match:
        return None
    day, month, year = match.groups()
    month_num = _MONTHS.get(month.lower())
    if not month_num:
        return None
    try:
        return datetime(int(year), month_num, int(day)).date().isoformat()
    except ValueError:
        return None


def _article_details(record: dict[str, Any], page: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    published = soup.select_one('[itemprop="dateCreated"][datetime], [itemprop="datePublished"][datetime]')
    if published:
        value = published.get("datetime", "")
        try:
            record["fecha_publicacion"] = datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
        except ValueError:
            pass
    description = soup.select_one('.introtext, .itemintrotext, [itemprop="articleBody"]')
    if description and description.get_text(" ", strip=True):
        record["descripcion"] = description.get_text(" ", strip=True)
    attachments: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        url = urljoin(record["url"], anchor["href"])
        if urlparse(url).hostname != ARCHIVE_HOST or not urlparse(url).path.lower().endswith((".pdf", ".doc", ".docx", ".odt")):
            continue
        attachments.setdefault(url, {"titulo": anchor.get_text(" ", strip=True) or url.rsplit("/", 1)[-1], "url": url})
    if attachments:
        record["adjuntos"] = list(attachments.values())
    return record


def read_archive(
    *,
    fetch: Callable[[urllib.request.Request], str] | None = None,
    max_pages: int = 100,
) -> tuple[list[dict[str, Any]], int, bool, list[str]]:
    """Read every Tablón archive page and article; report partial failures."""
    if fetch is None:
        fetch = fetch_text
    pending = [ARCHIVE_URL]
    visited: set[str] = set()
    records: dict[str, dict[str, Any]] = {}
    truncated = False
    while pending and len(visited) < max_pages:
        page_url = pending.pop(0)
        if page_url in visited:
            truncated = True
            continue
        visited.add(page_url)
        try:
            listing = fetch(urllib.request.Request(page_url, headers={"User-Agent": "homes-municipio-trijueque/1.0"}))
        except Exception:  # noqa: BLE001 - preserve partial official source coverage
            truncated = True
            continue
        parsed, next_pages = parse_archive_page(listing, page_url)
        for record in parsed:
            article_url = record["url"]
            try:
                details = fetch(urllib.request.Request(article_url, headers={"User-Agent": "homes-municipio-trijueque/1.0"}))
                _article_details(record, details)
            except Exception:  # noqa: BLE001 - keep the listed notice, flag missing detail page
                truncated = True
            record["id"] = "trijueque-web-" + hashlib.sha1(
                f"{ARCHIVE_HOST}|{record['documento_id']}".encode("utf-8")
            ).hexdigest()[:20]
            records.setdefault(record["id"], record)
        for url in next_pages:
            if url in visited or url in pending:
                truncated = True
            else:
                pending.append(url)
    if pending:
        truncated = True
    return list(records.values()), len(visited), truncated, sorted(visited)


class TrijuequeAyuntamientoAdapter(AyuntamientoAdapter):
    """Uses the shared Gestiona reader plus Trijueque's dedicated official archive."""

    @staticmethod
    def _disabled_feed(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        raise RuntimeError("Trijueque no tiene feed municipal de proyectos/licencias configurado")

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled_feed(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled_feed(out_jsonl, state_path)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled_feed(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled_feed(out_jsonl, state_path)

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        archive, pages, archive_truncated, _ = read_archive()
        union: dict[str, dict[str, Any]] = {row["id"]: row for row in board.anuncios}
        for row in archive:
            union.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=board.clicks + max(0, pages - 1),
            truncated=board.truncated or archive_truncated,
        )
