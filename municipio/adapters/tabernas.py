"""Tabernas public notice board adapter.

Current notices are read through the shared Gestiona reader. The municipal
website also advertises its legacy Diputación hosted notice board and public
archive. Those URLs currently return an anti-automation challenge, so this
adapter preserves current notices while marking the capture incomplete.
"""
from __future__ import annotations

from pathlib import Path
import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

LEGACY_HOSTS = ("www.tabernas.es", "www.dipalme.org")
LEGACY_CURRENT = (
    "https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/"
    "VporEntidadCategoria?OpenView&Count=5000&ExpandView&"
    "RestrictToCategory=Ayuntamiento+de+Tabernas"
)
LEGACY_ARCHIVE = (
    "https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/"
    "VporEntidadCategoria?OpenView&Count=5000&ExpandView&"
    "RestrictToCategory=Ayuntamiento+de+Tabernas"
)
USER_AGENT = "homes-municipio-tabernas/1.0 (public notice capture)"
_DATE = re.compile(r"Publicado:\s*(\d{1,2})/(\d{1,2})/(\d{4})", re.I)


def _legacy_rows(html: str, page_url: str) -> list[dict[str, Any]]:
    """Extract notice documents from a fully expanded Domino view page."""
    soup = BeautifulSoup(html, "html.parser")
    entries = soup.select("tr.domino-viewentry")
    documents: list[tuple[str, str]] = []
    for index, entry in enumerate(entries):
        document = entry.select_one('a[href*="OpenDocument"]')
        if document is None:
            continue
        detail_url = urljoin(page_url, document["href"])
        if urlparse(detail_url).hostname not in LEGACY_HOSTS:
            continue
        preceding = entries[index - 1].get_text(" ", strip=True) if index else ""
        title = preceding or document.get_text(" ", strip=True)
        documents.append((detail_url, title))

    def read_document(item: tuple[str, str]) -> dict[str, Any]:
        detail_url, title = item
        try:
            response = requests.get(detail_url, timeout=10, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            if urlparse(response.url).hostname not in LEGACY_HOSTS or "Request Rejected" in response.text:
                raise ValueError("official document page rejected")
        except (requests.RequestException, ValueError):
            return {
                "id": "tabernas-dipalme-" + hashlib.sha256(detail_url.encode()).hexdigest()[:24],
                "fuente": "tabernas_dipalme",
                "url": detail_url,
                "titulo": title,
            }

        detail = BeautifulSoup(response.content, "html.parser")
        text = re.sub(r"\s+", " ", detail.get_text(" ", strip=True))
        date_match = _DATE.search(text)
        date = None
        if date_match:
            month, day, year = (int(value) for value in date_match.groups())
            date = f"{year:04d}-{month:02d}-{day:02d}"
        attachments = []
        for link in detail.select('a[href]'):
            label = link.get_text(" ", strip=True).strip("[] ")
            href = urljoin(response.url, link["href"])
            if label.lower() == "descargar" and urlparse(href).hostname in LEGACY_HOSTS:
                attachments.append({"titulo": "Adjunto", "url": href})
        # Domino document metadata places its procedure and original category
        # after the publication date and before the repeated notice title.
        category_path = None
        if date_match:
            following = text[date_match.end():].strip()
            if title and title in following:
                category_path = following.split(title, 1)[0].strip(" -") or None
        procedure = None
        if category_path:
            parts = [part.strip() for part in category_path.split("-") if part.strip()]
            procedure = parts[0] if parts else None
        record: dict[str, Any] = {
            "id": "tabernas-dipalme-" + hashlib.sha256(detail_url.encode()).hexdigest()[:24],
            "fuente": "tabernas_dipalme",
            "url": detail_url,
            "titulo": title,
            "categoria": category_path,
            "procedimiento": procedure,
            "adjuntos": attachments,
        }
        if date:
            record["fecha_publicacion"] = date
        return record

    # Detail pages are independent. Bounded concurrency keeps a slow public
    # file server from making the municipal update run for minutes; map keeps
    # the source order stable.
    with ThreadPoolExecutor(max_workers=10) as pool:
        return list(pool.map(read_document, documents))


def _read_legacy_current(session: requests.Session) -> tuple[list[dict[str, Any]], int, bool]:
    url = LEGACY_CURRENT
    visited: set[str] = set()
    records: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    while url and url not in visited and pages < 500:
        visited.add(url)
        try:
            response = session.get(url, timeout=35)
            response.raise_for_status()
            if urlparse(response.url).hostname not in LEGACY_HOSTS or "Request Rejected" in response.text or "support ID" in response.text:
                truncated = True
                break
        except requests.RequestException:
            truncated = True
            break
        pages += 1
        for record in _legacy_rows(response.text, response.url):
            records.setdefault(record["id"], record)
        soup = BeautifulSoup(response.text, "html.parser")
        next_link = soup.select_one("td.domino-view-nav-next a[href]")
        next_url = urljoin(response.url, next_link["href"]) if next_link else None
        if next_url == url:
            truncated = True
            break
        url = next_url
    if url and pages >= 500:
        truncated = True
    return list(records.values()), pages, truncated


def _legacy_archive_blocked(session: requests.Session) -> bool:
    try:
        response = session.get(LEGACY_ARCHIVE, timeout=30)
        response.raise_for_status()
        return "Request Rejected" in response.text or "support ID" in response.text
    except requests.RequestException:
        return True


class TabernasAyuntamientoAdapter(AyuntamientoAdapter):
    """Read current Gestiona notices and discover the legacy municipal archive."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True, "reason": "No verified public planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona handles all active listings and its Wicket "Mostrar más"
        # pagination without category or date filters.
        current = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        legacy_rows, legacy_pages, legacy_incomplete = _read_legacy_current(session)
        # The archive database is a distinct, documented municipal mirror.
        # Check it as well; the provider currently rejects this public endpoint.
        legacy_incomplete = legacy_incomplete or _legacy_archive_blocked(session)
        by_id = {row["id"]: row for row in current.anuncios}
        for row in legacy_rows:
            by_id.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=current.clicks + max(legacy_pages - 1, 0),
            truncated=current.truncated or legacy_incomplete,
        )
