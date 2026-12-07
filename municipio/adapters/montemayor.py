"""Public municipal notice mirrors for Montemayor.

The EPRINSA Gestiona-style sede currently serves its generic "Sede
Electrónica Indeterminada" page. The municipal participation page remains a
public, official notice mirror, so we capture every announcement row exposed
there and report the unavailable sede as an incomplete source.
"""
from __future__ import annotations

import hashlib
import re
import urllib.request
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


PARTICIPACION_URL = "https://montemayor.es/ciudadano/participacion-ciudadana/"
SEDE_BOARD_URL = "https://montemayor.sedelectronica.es/board/"
USER_AGENT = "homes-municipio-montemayor/1.0"
_DATE_PARAM = re.compile(r"\d{2}-\d{2}-\d{4}(?: \d{2}:\d{2}:\d{2})?")


def _inserted_date(url: str) -> str | None:
    value = parse_qs(urlparse(url).query).get("pFechaInsercion", [""])[0]
    if not _DATE_PARAM.fullmatch(value):
        return None
    fmt = "%d-%m-%Y %H:%M:%S" if len(value) > 10 else "%d-%m-%Y"
    try:
        return datetime.strptime(value, fmt).date().isoformat()
    except ValueError:
        return None


def parse_participation_page(page: str, page_url: str = PARTICIPACION_URL) -> list[dict[str, Any]]:
    """Parse all notices listed on the municipal participation page.

    Each ``Anuncio`` record is retained, regardless of subject. Adjacent
    publication and BOP links are preserved as attachments; the BOP is only a
    link in the municipal mirror and is not crawled as a general provincial
    feed.
    """
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for link in soup.select("a[href]"):
        if link.get_text(" ", strip=True).casefold() != "anuncio":
            continue
        container = link.find_parent("p") or link.find_parent("td") or link.parent
        if not container:
            continue
        # A table cell is one notice in the source markup. In standalone
        # paragraphs, the preceding strong heading is the notice title.
        scope = container
        all_links = scope.select("a[href]")
        announcement = urljoin(page_url, link["href"])
        key = "montemayor-notice-" + hashlib.sha256(announcement.encode("utf-8")).hexdigest()[:24]
        if key in rows:
            continue

        title = ""
        for node in scope.find_all(["strong", "b"]):
            text = node.get_text(" ", strip=True)
            if text and text.casefold() != "anuncio":
                title = text
                break
        if not title:
            previous = scope.find_previous_sibling(["p", "strong", "b"])
            if previous:
                title = previous.get_text(" ", strip=True)
        if not title:
            title = scope.get_text(" ", strip=True)
        title = re.sub(r"\s+", " ", unescape(title)).strip(" |\t\r\n")
        attachments = []
        for item in all_links:
            url = urljoin(page_url, item["href"])
            if url == announcement:
                continue
            label = item.get_text(" ", strip=True)
            if url not in {entry["url"] for entry in attachments}:
                attachments.append({"titulo": label or "Documento", "url": url})

        row: dict[str, Any] = {
            "id": key,
            "fuente": "montemayor_participacion",
            "sede": "montemayor.es",
            "url": announcement,
            "url_listado": page_url,
            "titulo": title,
            "adjuntos": attachments,
        }
        date = _inserted_date(announcement)
        if date:
            row["fecha_publicacion"] = date
        rows[key] = row
    return list(rows.values())


def _fetch(url: str, timeout: float = 30) -> tuple[str, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read().decode("utf-8", "replace"), response.geturl()


def _next_page(soup: BeautifulSoup, current_url: str) -> str | None:
    for link in soup.select('a[rel="next"][href], a.next[href], .pagination a[href]'):
        target = urljoin(current_url, link["href"])
        if urlparse(target).hostname == "montemayor.es" and target != current_url:
            return target
    return None


def read_participation_pages(fetch_page: Any, start_url: str = PARTICIPACION_URL) -> tuple[list[dict[str, Any]], int, bool]:
    """Follow any official next-page links, stopping safely on loops/failures."""
    by_id: dict[str, dict[str, Any]] = {}
    visited: set[str] = set()
    url: str | None = start_url
    truncated = False
    while url and url not in visited:
        visited.add(url)
        try:
            page, final_url = fetch_page(url)
        except Exception:
            truncated = True
            break
        if urlparse(final_url).hostname != "montemayor.es":
            truncated = True
            break
        for row in parse_participation_page(page, final_url):
            by_id.setdefault(row["id"], row)
        url = _next_page(BeautifulSoup(page, "html.parser"), final_url)
    if url in visited:
        truncated = True
    return list(by_id.values()), max(0, len(visited) - 1), truncated


class MontemayorAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the public municipal list with accessible pages in its archive."""
        rows, clicks, truncated = read_participation_pages(_fetch)

        # The host is confirmed as official by the municipality, but at
        # capture time it does not serve the board: it returns a generic
        # tenant-selection page rather than a list (or an authoritative empty
        # board). Keep the gap visible alongside recovered municipal notices.
        try:
            board, _ = _fetch(board_url)
            if "Sede Electrónica Indeterminada" in board:
                truncated = True
            elif "AdvertisementBoardListPanel" in board:
                # The endpoint can still be parsed by the shared Gestiona
                # reader after the authority restores its tenant route.
                truncated = True
            else:
                truncated = True
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=rows, clicks=clicks, truncated=truncated)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se ha verificado un registro público de licencias o proyectos"}

    def backfill_proyectos(self, out_jsonl: Path):
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

