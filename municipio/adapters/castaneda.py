"""Castañeda: Gestiona board plus the official municipal employment archive."""

from __future__ import annotations

import hashlib
import html
import re
import urllib.request
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

from municipio.gestiona_board import BoardResult, read_board
from municipio.http import fetch_text

ARCHIVE_URL = "https://aytocastaneda.com/category/empleo-publico/"
ARCHIVE_URLS = (
    ("https://aytocastaneda.com/category/bandos-y-edictos/", "Anuncios, Bandos y Edictos"),
    (ARCHIVE_URL, "Empleo público"),
)
_CARD = re.compile(r'<div class="col1"[^>]*>(.*?)(?=<div class="col1"|$)', re.I | re.S)
_LISTING = re.compile(r'<a\s+class="text-dark"\s+href="([^"]+)">(.*?)</a>', re.I | re.S)
_CARD_DATE = re.compile(r'<div class="mb-1 text-muted">(.*?)</div>', re.I | re.S)
_NEXT = re.compile(r'<a\s+href="([^"]+)"\s*>\s*P[aá]gina siguiente', re.I)
_TAG = re.compile(r"<[^>]+>")
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(_TAG.sub(" ", fragment))).strip()


def _date(value: str) -> str | None:
    normalized = _text(value).lower()
    match = re.search(r"(\d{1,2})\s+([a-záéíóú]+),?\s+(\d{4})", normalized)
    if match:
        day, month, year = match.groups()
    else:
        match = re.search(r"([a-záéíóú]+)\s+(\d{1,2}),?\s+(\d{4})", normalized)
        if not match:
            return None
        month, day, year = match.groups()
    month_num = _MONTHS.get(month)
    if not month_num:
        return None
    try:
        return datetime(int(year), month_num, int(day)).date().isoformat()
    except ValueError:
        return None


def parse_archive_page(source: str, page_url: str, category: str | None = None) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one official municipal WordPress notice archive page."""
    rows = []
    for card_match in _CARD.finditer(source):
        card = card_match.group(1)
        match = _LISTING.search(card)
        if not match:
            continue
        url = urljoin(page_url, html.unescape(match.group(1)))
        title = _text(match.group(2))
        date_match = _CARD_DATE.search(card)
        published = _date(date_match.group(1)) if date_match else None
        stable = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
        rows.append({
            "id": f"castaneda-web-empleo-{stable}",
            "fuente": "portal_municipal_archivo",
            "sede": "aytocastaneda.com",
            "documento_id": None,
            "url": url,
            "titulo": title,
            "fecha_publicacion": published,
            "categoria": category or ("Empleo público" if "empleo-publico" in page_url else "Anuncios, Bandos y Edictos"),
        })
    next_match = _NEXT.search(source)
    next_url = urljoin(page_url, html.unescape(next_match.group(1))) if next_match else None
    return rows, next_url


def read_employment_archive(
    archive_url: str = ARCHIVE_URL,
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = 100,
    fetch_detail: Callable[[str], str] | None = None,
    category: str | None = None,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read every page linked by the municipal archive's explicit next-page link."""
    if fetch is None:
        def fetch(url: str) -> str:
            return fetch_text(urllib.request.Request(url, headers={"User-Agent": "homes-municipio-castaneda/1.0"}))
    if fetch_detail is None:
        fetch_detail = fetch

    page_url = archive_url
    seen_pages: set[str] = set()
    by_id: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    while page_url:
        if page_url in seen_pages or pages >= max_pages:
            truncated = True
            break
        seen_pages.add(page_url)
        try:
            body = fetch(page_url)
        except Exception:
            truncated = True
            break
        pages += 1
        rows, next_url = parse_archive_page(body, page_url, category)
        for row in rows:
            by_id.setdefault(row["id"], row)
        if not rows:
            # A reachable archive page with no recognized listing is not proof
            # that the collection is empty or complete.
            truncated = True
            break
        for row in rows:
            try:
                detail = fetch_detail(row["url"])
                description, attachments = _detail_metadata(detail, row["url"])
                if description:
                    row["descripcion"] = description
                if attachments:
                    row["adjuntos"] = attachments
            except Exception:
                # The archive listing is still captured; indicate detail-page gap.
                truncated = True
        if next_url and next_url in seen_pages:
            truncated = True
            break
        page_url = next_url
    return list(by_id.values()), pages, truncated


def _detail_metadata(source: str, page_url: str) -> tuple[str | None, list[str]]:
    paragraphs = [_text(p) for p in re.findall(r"<p\b[^>]*>(.*?)</p>", source, re.I | re.S)]
    description = next(
        (p for p in paragraphs if p and not any(generic in p.casefold() for generic in ("saludo del alcalde", "más información"))),
        None,
    )
    attachments = []
    for href in re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\']', source, re.I):
        absolute = urljoin(page_url, html.unescape(href))
        if re.search(r"\.(?:pdf|docx?|xlsx?|odt)(?:[?#]|$)", absolute, re.I):
            if absolute not in attachments:
                attachments.append(absolute)
    return description, attachments


class CastanedaAyuntamientoAdapter:
    """Portal adapter. Project and licence feeds are deliberately disabled."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        self.slug = slug
        self.config = config or {}
        self.base_url = base_url or "https://castaneda.sedelectronica.es"

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("Castañeda no tiene feed de licencias configurado")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("Castañeda no tiene feed de licencias configurado")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("Castañeda no tiene feed verificado de proyectos")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("Castañeda no tiene feed verificado de proyectos")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The main Gestiona list is read by the shared, cookie-aware reader.
        board = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        archive: list[dict[str, Any]] = []
        pages = 0
        archive_truncated = False
        for archive_url, category in ARCHIVE_URLS:
            rows, page_count, is_truncated = read_employment_archive(archive_url, category=category)
            archive.extend(rows)
            pages += page_count
            archive_truncated = archive_truncated or is_truncated
        merged: dict[str, dict[str, Any]] = {}
        for item in [*board.anuncios, *archive]:
            merged.setdefault(item["id"], item)
        return BoardResult(
            board_url=board_url,
            anuncios=list(merged.values()),
            clicks=board.clicks + pages,
            truncated=board.truncated or archive_truncated,
        )
