"""Capture of Sorbas's public electronic notice board.

The current board is the public ``/board`` page at sede.sorbas.es. It uses
Wicket's "Mostrar más" AJAX control, so each request must reuse the session
cookie. The previous official municipal site links a public historical board
hosted by Diputación de Almería; access failures there are reported as partial
coverage while retaining notices from the current seat.
"""
from __future__ import annotations

import hashlib
import html
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

CURRENT_BOARD = "https://sede.sorbas.es/board"
LEGACY_BOARD_URLS = (
    "https://www.sorbas.es/Servicios/cmsdipro/index.nsf/"
    "tablon_view_entidad_rol.xsp?p=Sorbas",
    "https://www.sorbas.es/Servicios/cmsdipro/index.nsf/"
    "tablonhp_view.xsp?p=Sorbas",
)
USER_AGENT = "homes-municipio-anuncios/1.0"
MAX_CLICKS = 60
_CLICK = re.compile(r"wicketAjaxGet\(\s*['\"]([^'\"]+)['\"]", re.I)
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso_date(value: str) -> str | None:
    match = _DATE.match(value.strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        from datetime import date

        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _row_record(row: Any, board_url: str) -> dict[str, Any] | None:
    cells: dict[str, Any] = {}
    for cell in row.select("td[class]"):
        for css_class in cell.get("class", []):
            if css_class.startswith("class_"):
                cells[css_class] = cell
                break

    def value(key: str) -> str:
        cell = cells.get(key)
        return cell.get_text(" ", strip=True) if cell else ""

    title_cell = cells.get("class_name")
    title = value("class_name")
    if not title or title.lower() == "documento":
        return None

    document_links = []
    if title_cell:
        for link in title_cell.select("a[href]"):
            target = urljoin(board_url, html.unescape(link.get("href", "")))
            if urlparse(target).scheme in {"http", "https"}:
                item = {
                    "titulo": link.get_text(" ", strip=True) or title,
                    "url": target,
                }
                if item not in document_links:
                    document_links.append(item)
    document_url = document_links[0]["url"] if document_links else board_url
    match = re.search(r"/preview-document/([0-9a-f-]{36})(?:$|[?#])", document_url, re.I)
    identity = match.group(1).lower() if match else hashlib.sha256(
        (document_url + "|" + title + "|" + value("class_folderCode")).encode("utf-8")
    ).hexdigest()[:24]

    record: dict[str, Any] = {
        "id": f"sorbas-board-{identity}",
        "titulo": title,
        "url": document_url,
        "source_url": board_url,
        "expediente": value("class_folderCode") or None,
        "procedimiento": value("class_folderName") or None,
        "categoria": value("class_boardCategory") or None,
        "descripcion": value("class_description") or None,
        "fecha_publicacion": _iso_date(value("class_dateFrom")) or None,
        "adjuntos": document_links,
    }
    return record


def parse_board_page(page: str, board_url: str) -> tuple[list[dict[str, Any]], str | None, bool]:
    """Return page rows, next Wicket URL, and whether a board was recognized."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.AdvertisementBoardListPanel")
    if table is not None:
        records = [
            record
            for row in table.select("tr")
            if (record := _row_record(row, board_url)) is not None
        ]
        recognized = bool(table.select("tr.headers")) or bool(records)
    else:
        records = [
            record
            for row in soup.select("tr")
            if (record := _row_record(row, board_url)) is not None
        ]
        recognized = bool(records)

    more = soup.select_one(".more_results button[onclick]")
    click_url = None
    if more:
        match = _CLICK.search(more.get("onclick", ""))
        if match:
            click_url = urljoin(board_url, html.unescape(match.group(1)))
    return records, click_url, recognized


def parse_wicket_response(response: str, board_url: str) -> tuple[list[dict[str, Any]], str | None, bool]:
    """Extract replacement rows and the next control from a Wicket XML reply."""
    try:
        root = ElementTree.fromstring(response)
    except ElementTree.ParseError:
        return [], None, False
    if root.tag != "ajax-response":
        return [], None, False
    records: dict[str, dict[str, Any]] = {}
    next_url = None
    found_component = False
    for component in root.findall("component"):
        body = component.text or ""
        if not body:
            continue
        found_component = True
        page_rows, page_next, _ = parse_board_page(body, board_url)
        for row in page_rows:
            records.setdefault(row["id"], row)
        if page_next:
            next_url = page_next
    return list(records.values()), next_url, found_component


class SorbasAyuntamientoAdapter(AyuntamientoAdapter):
    """Read all available official notice rows without category filtering."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        first = session.get(board_url, timeout=35)
        first.raise_for_status()
        if urlparse(first.url).hostname != urlparse(board_url).hostname:
            raise ValueError(f"Unexpected board redirect: {first.url}")
        records, next_url, recognized = parse_board_page(first.text, board_url)
        if not recognized:
            raise ValueError(f"No se reconoce el tablón público de Sorbas: {board_url}")

        by_id = {row["id"]: row for row in records}
        clicks = 0
        truncated = False
        seen_requests: set[str] = set()
        while next_url and clicks < MAX_CLICKS:
            if next_url in seen_requests:
                truncated = True
                break
            seen_requests.add(next_url)
            try:
                response = session.get(
                    next_url,
                    timeout=35,
                    headers={
                        "Wicket-Ajax": "true",
                        "Wicket-Ajax-BaseURL": urlparse(board_url).path.lstrip("/") or "board",
                        "Accept": "text/xml",
                    },
                )
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                break
            clicks += 1
            if "<ajax-response" not in response.text or not response.text.rstrip().endswith("</ajax-response>"):
                truncated = True
                break
            page_rows, page_next, valid_reply = parse_wicket_response(response.text, board_url)
            if not valid_reply:
                truncated = True
                break
            new_ids = {row["id"] for row in page_rows} - set(by_id)
            for row in page_rows:
                by_id.setdefault(row["id"], row)
            if not page_rows and page_next:
                truncated = True
                break
            if not new_ids and page_next:
                truncated = True
                break
            next_url = page_next
        if next_url and clicks >= MAX_CLICKS:
            truncated = True

        # This archive is explicitly linked from the previous official seat.
        # It is a separate, dedicated municipal board, so failures are a gap.
        legacy_urls = self.config.get("legacy_board_urls") or LEGACY_BOARD_URLS
        for legacy_url in legacy_urls:
            try:
                archive = session.get(str(legacy_url), timeout=25)
                archive.raise_for_status()
                # The previous board/archive uses a different CMS layout. Until
                # its public response can be parsed, a response is still a gap.
                if "Request Rejected" in archive.text or "URL solicitada fue rechazada" in archive.text:
                    truncated = True
                else:
                    truncated = True
            except requests.RequestException:
                truncated = True

        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=clicks,
            truncated=truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
