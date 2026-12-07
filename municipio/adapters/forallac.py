"""Public Forallac seat notice board reader and empty legacy project hooks."""
from __future__ import annotations

import hashlib
import html
import re
import time
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://forallac.eadministracio.cat/board"
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_MORE = re.compile(r"wicketAjaxGet\(\s*['\"]([^'\"]+)['\"]", re.I | re.S)


def _iso(value: str | None) -> str | None:
    match = _DATE.match((value or "").strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_board_page(page: str, board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse all rows in a current board HTML page without category filtering."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    row_nodes = soup.select("table.AdvertisementBoardListPanel tbody tr") or soup.select("tr")
    for row in row_nodes:
        cells = {cell.get("class", [""])[0]: cell for cell in row.select("td[class]")}
        title_cell = cells.get("class_name")
        if not title_cell:
            continue
        document = title_cell.select_one('a[href*="/preview-document/"]')
        if not document:
            continue
        title = (document.get("title") or document.get_text(" ", strip=True)).strip()
        doc_url = urljoin(board_url, html.unescape(document.get("href", "")))
        doc_match = re.search(r"/preview-document/([^/?#]+)", doc_url)
        if not title or not doc_match:
            continue

        def cell_text(key: str) -> str | None:
            cell = cells.get(key)
            text = cell.get_text(" ", strip=True) if cell else ""
            return text or None

        # Preserve links shown alongside the document title (for example a BOP
        # copy), in addition to the public preview-document URL.
        attachments = []
        for link in title_cell.select("a[href]"):
            link_url = urljoin(board_url, html.unescape(link.get("href", "")))
            if link_url == doc_url or not link_url.startswith(("http://", "https://")):
                continue
            attachments.append({"titulo": link.get_text(" ", strip=True) or link.get("title") or link_url,
                                "url": link_url})
        published = _iso(cell_text("class_dateFrom"))
        description = cell_text("class_description")
        record: dict[str, Any] = {
            "id": "forallac-board-" + hashlib.sha256(f"forallac.eadministracio.cat|{doc_match.group(1)}".encode()).hexdigest()[:24],
            "fuente": "forallac.eadministracio.cat",
            "sede": "forallac.eadministracio.cat",
            "documento_id": doc_match.group(1),
            "titulo": title,
            "url": doc_url,
            "fecha_publicacion": published,
            "expediente": cell_text("class_folderCode"),
            "procedimiento": cell_text("class_folderName"),
            "categoria": cell_text("class_boardCategory"),
            "descripcion": description,
            "adjuntos": attachments,
        }
        rows.append(record)
    return rows


def _more_url(page: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    pager = soup.select_one(".more_results")
    if not pager:
        return None
    match = _MORE.search(str(pager))
    return html.unescape(match.group(1)) if match else None


def _document_attachments(page: str, document_url: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(page, "html.parser")
    info = soup.select_one("#validationPageInfoDocument")
    if not info:
        return []
    attachments = []
    for link in info.select("a[href]"):
        href = urljoin(document_url, html.unescape(link.get("href", "")))
        if href.startswith(("http://", "https://")):
            attachments.append({"titulo": link.get_text(" ", strip=True) or "Document", "url": href})
    return attachments


def _ajax_rows(response: str, board_url: str) -> tuple[list[dict[str, Any]], str | None, bool]:
    """Return appended row records, next more URL, and explicit hidden-pager flag."""
    try:
        root = ET.fromstring(response)
    except ET.ParseError:
        return [], None, False
    if root.tag != "ajax-response":
        return [], None, False
    rows: list[dict[str, Any]] = []
    for component in root.findall("component"):
        fragment = component.text or ""
        rows.extend(parse_board_page(fragment, board_url))
    next_url = None
    hidden = False
    for node in root.findall("component"):
        fragment = BeautifulSoup(node.text or "", "html.parser")
        pager = fragment.select_one(".more_results")
        if pager:
            match = _MORE.search(str(pager))
            if match:
                next_url = html.unescape(match.group(1))
        hidden = hidden or any(
            element.get("style", "").replace(" ", "").rstrip(";") == "display:none"
            and not element.get_text(" ", strip=True)
            for element in fragment.select("div[id]")
        )
    return rows, next_url, hidden


class ForallacAyuntamientoAdapter(AyuntamientoAdapter):
    """Reader for the official electronic notice board of Forallac."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://forallac.cat")
        self._session = requests.Session()

    def read_anuncios(self, board_url: str) -> BoardResult:
        url = board_url or BOARD_URL
        headers = {"User-Agent": "homes-municipio-forallac/1.0"}
        first = self._session.get(url, headers=headers, timeout=45)
        first.raise_for_status()
        if hasattr(first, "encoding"):
            first.encoding = first.encoding or "utf-8"
        records = {r["id"]: r for r in parse_board_page(first.text, url)}
        if not records:
            # A zero-row board is complete only when the official page rendered
            # its recognized notice list, not on an error/login shell.
            if "AdvertisementBoardListPanel" not in first.text:
                raise ValueError(f"{url}: respuesta sin tabla pública de anuncios")
        more = _more_url(first.text)
        clicks = 0
        seen: set[str] = set()
        truncated = False
        while more and clicks < 60:
            target = urljoin(url, more)
            if target in seen:
                truncated = True
                break
            seen.add(target)
            time.sleep(float(self.config.get("request_delay_s", 0.15)))
            try:
                response = self._session.get(target, headers={
                    **headers, "Wicket-Ajax": "true", "Wicket-Ajax-BaseURL": "board",
                    "Accept": "text/xml", "Referer": url,
                }, timeout=45)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                break
            clicks += 1
            page_rows, next_url, hidden = _ajax_rows(response.text, url)
            if "<ajax-response" not in response.text or not response.text.rstrip().endswith("</ajax-response>"):
                truncated = True
                break
            before = len(records)
            for record in page_rows:
                records.setdefault(record["id"], record)
            if not page_rows and not hidden:
                truncated = True
                break
            if next_url:
                more = next_url
            elif hidden:
                more = None
            elif len(records) == before:
                truncated = True
                break
            else:
                # No next button is an end marker only when Wicket explicitly
                # returned its hidden replacement component.
                truncated = True
                break
        if more and clicks >= 60:
            truncated = True
        # The public preview pages expose the actual downloadable copies and
        # their source-created document metadata. Visit each once.
        for record in records.values():
            try:
                time.sleep(float(self.config.get("request_delay_s", 0.15)))
                detail = self._session.get(record["url"], headers=headers, timeout=45)
                detail.raise_for_status()
                record["adjuntos"].extend(_document_attachments(detail.text, record["url"]))
            except requests.RequestException:
                truncated = True
        # The seat still links its former AOC e-TAULER as "ANTIC TAULER".
        # Its public React shell currently exposes no list, and its advertised
        # data route returns 405; do not claim the cross-source archive union
        # is complete while that official history remains unreadable.
        if self.config.get("archive_url"):
            truncated = True
        return BoardResult(url, list(records.values()), clicks, truncated)

    # There is no live, publicly readable project inventory at present: the
    # official WordPress planning page denies direct reads (403). Keep these
    # hooks deterministic while the manifest disables normal project ingestion.
    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
