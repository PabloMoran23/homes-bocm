"""Official notice sources for Santa Maria del Camí.

The live notice board is Gestiona.  The municipal Drupal site also publishes
an announcements archive with document attachments, so both lists are read
and returned as a deduplicated union.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URL = "https://ajsantamariadelcami.sedelectronica.es/board/"
ARCHIVE_URL = "https://ajsantamariadelcami.net/ca/anuncis"
SITE_HOST = "ajsantamariadelcami.net"
MAX_ARCHIVE_PAGES = 100


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def _date(value: str | None) -> str | None:
    """Normalize only dates explicitly printed by a source."""
    if not value:
        return None
    match = re.search(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b", value)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_archive_page(
    page: str,
    page_url: str = ARCHIVE_URL,
    *,
    fetch: Callable[[str], str] | None = None,
) -> tuple[list[dict], str | None]:
    """Parse one official Drupal archive page and its next-page link."""
    soup = BeautifulSoup(page, "html.parser")
    view = soup.select_one(".view-advertisements")
    if view is None:
        raise ValueError(f"No official advertisements view found at {page_url}")
    records: list[dict] = []
    for row in view.select(".views-row"):
        title_link = row.select_one(".views-field-title a[href]")
        if title_link is None:
            continue
        title = _clean(title_link.get_text(" ", strip=True))
        detail_url = urljoin(page_url, title_link["href"])
        if urlparse(detail_url).hostname != SITE_HOST:
            continue
        if fetch is None:
            detail_response = requests.get(detail_url, timeout=30, headers={"User-Agent": "homes-municipio-santa-maria/1.0"})
            detail_response.raise_for_status()
            detail_html = detail_response.text
        else:
            detail_html = fetch(detail_url)
        detail = BeautifulSoup(detail_html, "html.parser")
        body = detail.select_one(".node--type-advertisement") or detail.select_one("main") or detail
        attachments = []
        for link in body.select("a[href]"):
            href = urljoin(detail_url, link["href"])
            if urlparse(href).hostname != SITE_HOST:
                continue
            if "/sites/" not in urlparse(href).path and not re.search(r"\.(pdf|docx?|xlsx?|odt|zip)$", urlparse(href).path, re.I):
                continue
            attachments.append({"titulo": _clean(link.get_text(" ", strip=True)), "url": href})
        # Node publish dates and announcement dates are not exposed in the
        # listing or detail content; do not infer them from attachment names.
        published = None
        date_node = body.select_one("time[datetime]")
        if date_node:
            published = _date(date_node.get("datetime"))
        identity = detail_url.rstrip("/")
        records.append({
            "id": "smc-web-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
            "fuente": "web_municipal_anuncis",
            "url": detail_url,
            "titulo": title,
            "fecha_publicacion": published,
            "adjuntos": attachments,
        })
    next_link = soup.select_one(".pager__item--next a[href], li.pager__item--next a[href], a[rel=next]")
    next_url = urljoin(page_url, next_link["href"]) if next_link else None
    if next_url and urlparse(next_url).hostname != SITE_HOST:
        next_url = None
    return records, next_url


def read_archive(
    archive_url: str = ARCHIVE_URL,
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Read all pages and detail documents from the official municipal archive."""
    if fetch is None:
        def fetch(url: str) -> str:
            response = requests.get(url, timeout=30, headers={"User-Agent": "homes-municipio-santa-maria/1.0"})
            response.raise_for_status()
            return response.text

    visited: set[str] = set()
    records: dict[str, dict] = {}
    url: str | None = archive_url
    truncated = False
    while url:
        canonical = url.split("#", 1)[0]
        if canonical in visited:
            truncated = True
            break
        visited.add(canonical)
        try:
            page = fetch(canonical)
            rows, next_url = parse_archive_page(page, canonical, fetch=fetch)
        except Exception:
            truncated = True
            break
        for record in rows:
            records.setdefault(record["id"], record)
        if next_url and next_url in visited:
            truncated = True
            break
        url = next_url
        if url and len(visited) >= max_pages:
            truncated = True
            break
    return BoardResult(archive_url, list(records.values()), max(0, len(visited) - 1), truncated)


class SantaMariaDelCamiAdapter(AyuntamientoAdapter):
    """Gestiona + official municipal archive union; planning feed is not active."""

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"status": "skipped", "rows": 0, "reason": "No se ha verificado un inventario municipal público de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"status": "skipped", "rows": 0, "reason": "La página municipal de urbanismo enlaza normativa y visores, no un feed de expedientes/proyectos activos."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        live = read_board(board_url)
        archive = read_archive()
        by_id = {row["id"]: row for row in live.anuncios}
        for row in archive.anuncios:
            by_id.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=live.clicks + archive.clicks,
            truncated=live.truncated or archive.truncated,
        )
