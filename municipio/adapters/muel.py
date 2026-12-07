"""Muel notice capture: Gestiona board plus the municipal Bando archive."""
from __future__ import annotations

import hashlib
import re
import urllib.request
from datetime import date
from html import unescape
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://muel.sedelectronica.es/board/"
BANDO_ARCHIVE_URL = "https://muel.es/category/bando/"
SITE_HOST = "muel.es"
USER_AGENT = "homes-municipio-muel/1.0"


def _absolute_muel_url(url: str, base: str) -> str | None:
    absolute = urljoin(base, unescape(url)).split("#", 1)[0]
    parsed = urlparse(absolute)
    if parsed.scheme != "https" or parsed.hostname != SITE_HOST:
        return None
    return absolute


def _iso_date(raw: str | None) -> str | None:
    if not raw:
        return None
    match = re.search(r"\d{4}-\d{2}-\d{2}", raw)
    if match:
        try:
            return date.fromisoformat(match.group()).isoformat()
        except ValueError:
            return None
    return None


def _decode_embedded_markup(page: str) -> str:
    """The municipal host sometimes returns archive markup JSON-escaped."""
    if r'<h2 class=\"entry-title\"' not in page and r'<div class=\"post-content\"' not in page:
        return page
    decoded = page.replace(r'\"', '"').replace(r'\/', '/').replace(r'\t', ' ')
    decoded = decoded.replace(r'\r', ' ').replace(r'\n', ' ')
    return re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), decoded)


def parse_bando_archive(page: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse one official WordPress Bando archive page and its next-page link."""
    soup = BeautifulSoup(_decode_embedded_markup(page), "html.parser")
    template = soup.select_one('script[type="text/template"]')
    posts = BeautifulSoup(template.string or template.get_text(), "html.parser") if template else soup
    records: dict[str, dict] = {}
    for heading in posts.select("h2.entry-title"):
        link = heading.select_one("a[href]")
        if not link:
            continue
        source_url = _absolute_muel_url(link["href"], page_url)
        if not source_url:
            continue
        card = heading.find_parent(class_=re.compile(r"post-content")) or heading.parent
        time_tag = card.select_one("time[datetime], .updated") if card else None
        published = _iso_date(time_tag.get("datetime") or time_tag.get_text(" ", strip=True)) if time_tag else None
        summary = card.select_one(".entry-summary, .excerpt, .post-excerpt") if card else None
        description = summary.get_text(" ", strip=True) if summary else ""
        slug = urlparse(source_url).path.strip("/").replace("/", "-")
        stable_id = "muel-bando-" + hashlib.sha256(source_url.encode()).hexdigest()[:20]
        records.setdefault(stable_id, {
            "id": stable_id,
            "fuente": "web_municipal_bando",
            "sede": SITE_HOST,
            "url": source_url,
            "url_fuente": page_url,
            "documento_id": slug,
            "titulo": link.get_text(" ", strip=True),
            "fecha_publicacion": published,
            "categoria": "Bando",
            "descripcion": description,
            "adjuntos": [],
        })
    next_link = soup.select_one(".pagination a.next[href], a.next.page-numbers[href]")
    next_url = _absolute_muel_url(next_link["href"], page_url) if next_link else None
    return list(records.values()), next_url


def enrich_bando_record(record: dict, page: str) -> dict:
    """Add full published body, date and document links from the notice page."""
    soup = BeautifulSoup(_decode_embedded_markup(page), "html.parser")
    article = soup.select_one("article") or soup
    body = article.select_one(".entry-content") or article
    text = body.get_text(" ", strip=True)
    if text:
        record["descripcion"] = text
    date_tag = article.select_one("time[datetime]")
    if date_tag:
        record["fecha_publicacion"] = _iso_date(date_tag.get("datetime"))
    attachments = []
    for link in body.select("a[href]"):
        url = _absolute_muel_url(link["href"], record["url"])
        if not url:
            continue
        if re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods)(?:$|\?)", url, re.I):
            attachments.append({"titulo": link.get_text(" ", strip=True), "url": url})
    record["adjuntos"] = attachments
    return record


def read_bando_archive(
    archive_url: str = BANDO_ARCHIVE_URL,
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = 100,
) -> BoardResult:
    """Read every page and every published post in the official Bando category."""
    if fetch is None:
        def fetch(url: str) -> str:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=35) as response:
                final = response.geturl()
                if urlparse(final).hostname != SITE_HOST:
                    raise ValueError(f"Unexpected redirect outside {SITE_HOST}: {final}")
                return response.read().decode("utf-8", "replace")

    collected: dict[str, dict] = {}
    visited: set[str] = set()
    current: str | None = archive_url
    truncated = False
    clicks = 0
    while current:
        if current in visited or len(visited) >= max_pages:
            truncated = True
            break
        visited.add(current)
        try:
            archive_html = fetch(current)
        except Exception:
            truncated = True
            break
        rows, next_url = parse_bando_archive(archive_html, current)
        if not rows:
            # The category archive is known to have posts; an empty page is not proof
            # of a complete empty archive.
            truncated = True
            break
        for row in rows:
            try:
                full_page = fetch(row["url"])
                enrich_bando_record(row, full_page)
            except Exception:
                truncated = True
                continue
            collected.setdefault(row["id"], row)
        if next_url:
            clicks += 1
        current = next_url
    return BoardResult(archive_url, list(collected.values()), clicks, truncated)


class MuelAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipality's notices; project/licence feeds are disabled."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        gestiona = read_board(board_url)
        archive_url = str(self.config.get("bando_archive_url") or BANDO_ARCHIVE_URL)
        bandos = read_bando_archive(archive_url)
        merged: dict[str, dict] = {}
        for row in [*gestiona.anuncios, *bandos.anuncios]:
            merged.setdefault(str(row["id"]), row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(merged.values()),
            clicks=gestiona.clicks + bandos.clicks,
            truncated=gestiona.truncated or bandos.truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"disabled": True, "reason": "No verified municipal project feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
