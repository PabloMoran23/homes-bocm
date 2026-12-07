"""Public notice board reader for Cenlle's esPublico electronic office."""
from __future__ import annotations

import hashlib
import html
import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://cenlle.sedelectronica.gal/board"
HOME_URL = "https://cenlle.sedelectronica.gal/info.0"
_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_AJAX = re.compile(r"wicketAjaxGet\(\s*['\"]([^'\"]+)['\"]", re.I)
_MORE = re.compile(r"M[aá]is\s+publicaci[oó]ns", re.I)
_DOCUMENT = re.compile(r"/preview-document/([0-9a-f-]{36})(?:$|[?#])", re.I)
_CREATED = re.compile(r"Data de creación\s*[:\n]?\s*(\d{1,2})[-/]([A-Za-záéíóúñ]+|\d{1,2})[-/](\d{4})", re.I)
_MONTHS = {
    "jan": 1, "xan": 1, "ene": 1, "feb": 2, "mar": 3, "abr": 4,
    "may": 5, "mai": 5, "jun": 6, "jul": 7, "xul": 7, "ago": 8,
    "sep": 9, "set": 9, "oct": 10, "out": 10, "nov": 11, "dec": 12, "dic": 12,
}


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(BeautifulSoup(value, "html.parser").get_text(" ", strip=True))).strip()


def _iso(value: str) -> str | None:
    match = _DATE.search(value)
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_board(page: str, board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse all notice rows, preserving the original catalog fields."""
    host = urlparse(board_url).netloc.lower()
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for row in soup.select("tr"):
        cells = {cell.get("class", [""])[0]: cell for cell in row.select("td[class]")}
        title_cell = cells.get("class_name")
        if not title_cell:
            continue
        link = title_cell.select_one('a[href*="/preview-document/"]')
        title = _clean(link.get_text(" ", strip=True) if link else title_cell.get_text(" ", strip=True))
        if not title:
            continue
        source_url = urljoin(board_url, link.get("href")) if link else board_url
        match = _DOCUMENT.search(urlparse(source_url).path)
        identity = match.group(1).lower() if match else hashlib.sha256(
            (host + "|" + title + "|" + _clean(row.get_text(" ", strip=True))).encode("utf-8")
        ).hexdigest()
        rec: dict[str, Any] = {
            "id": f"cenlle-espublico-{identity}",
            "fuente": "cenlle_espublico",
            "sede": host,
            "documento_id": match.group(1).lower() if match else None,
            "url": source_url,
            "titulo": title,
        }
        for css, key in (
            ("class_folderCode", "expediente"),
            ("class_folderName", "procedimiento"),
            ("class_boardCategory", "categoria"),
            ("class_description", "descripcion"),
        ):
            cell = cells.get(css)
            value = _clean(cell.get_text(" ", strip=True)) if cell else ""
            if value:
                rec[key] = value
        publication_cell = cells.get("class_dateFrom") or cells.get("class_startDate")
        published = _iso(publication_cell.get_text(" ", strip=True)) if publication_cell else None
        if published:
            rec["fecha_publicacion"] = published
        attachments = []
        for attachment in row.select('a[href]'):
            attachment_url = urljoin(board_url, attachment.get("href", ""))
            if attachment_url == source_url:
                continue
            attachments.append({"titulo": _clean(attachment.get_text(" ", strip=True)), "url": attachment_url})
        if attachments:
            rec["adjuntos"] = attachments
        records.setdefault(rec["id"], rec)
    return list(records.values())


def _home_records(fragment: str, home_url: str) -> list[dict[str, Any]]:
    """Convert home-page announcement cards to the common record shape."""
    soup = BeautifulSoup(fragment, "html.parser")
    records = []
    for item in soup.select("ul.advertisement li"):
        link = item.select_one('a[href*="/preview-document/"]')
        if not link:
            continue
        url = urljoin(home_url, link["href"])
        match = _DOCUMENT.search(urlparse(url).path)
        if not match:
            continue
        title = _clean(link.get_text(" ", strip=True))
        desc = _clean(item.get_text(" ", strip=True))
        # The card gives only a month/day, without a year. Do not infer one.
        records.append({
            "id": f"cenlle-espublico-{match.group(1).lower()}",
            "fuente": "cenlle_espublico",
            "sede": urlparse(home_url).netloc.lower(),
            "documento_id": match.group(1).lower(),
            "url": url,
            "titulo": title,
            **({"descripcion": desc[len(title):].strip()} if desc.startswith(title) and desc != title else {}),
        })
    return records


def _ajax_fragments(response: str) -> tuple[list[str], bool]:
    try:
        root = ET.fromstring(response)
    except ET.ParseError:
        return [], False
    if root.tag != "ajax-response":
        return [], False
    return [component.text or "" for component in root.findall("component")], True


def _document_metadata(page: str, document_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    result: dict[str, Any] = {}
    body = _clean(soup.get_text(" ", strip=True))
    match = _CREATED.search(body)
    if match:
        day, month, year = match.groups()
        month_num = int(month) if month.isdigit() else _MONTHS.get(month[:3].lower())
        if month_num:
            try:
                result["fecha_documento"] = date(int(year), month_num, int(day)).isoformat()
            except ValueError:
                pass
    iframe = soup.select_one('iframe[src*="/preview/pdf/"]')
    if iframe:
        result["adjuntos"] = [{"titulo": "Documento PDF", "url": urljoin(document_url, iframe["src"])}]
    return result


class CenlleAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipality's official public board and home feed."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.board_url = str((config or {}).get("board_url") or BOARD_URL)
        self.home_url = str((config or {}).get("home_url") or HOME_URL)

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[..., str] | None = None,
        max_clicks: int = 60,
        delay_s: float = 0.0,
        sleep: Callable[[float], None] = time.sleep,
    ) -> BoardResult:
        session = requests.Session()

        def network_fetch(url: str, headers: dict[str, str] | None = None) -> str:
            response = session.get(url, timeout=40, headers={"User-Agent": "homes-municipio-cenlle/1.0", **(headers or {})})
            response.raise_for_status()
            return response.text

        get = fetch or network_fetch
        first = get(board_url)
        rows = parse_board(first, board_url)
        if not rows:
            raise ValueError(f"El tablón oficial no contiene filas interpretables: {board_url}")
        by_id = {row["id"]: row for row in rows}
        truncated = False
        clicks = 0

        # The home board exposes a separate Wicket "Máis publicacións" loader.
        # Union it with /board because it can expose additional official notices.
        try:
            home_page = get(self.home_url)
        except Exception:
            home_page = ""
            truncated = True
        for row in _home_records(home_page, self.home_url):
            by_id.setdefault(row["id"], row)
        previous = home_page
        seen_requests: set[str] = set()
        while _MORE.search(previous):
            button = next(
                (candidate for candidate in re.finditer(r"<button\b[^>]*>.*?</button>", previous, re.I | re.S)
                 if _MORE.search(candidate.group(0))),
                None,
            )
            match = _AJAX.search(button.group(0)) if button else None
            if not match:
                truncated = True
                break
            ajax_url = urljoin(self.home_url, html.unescape(match.group(1)))
            if ajax_url in seen_requests or clicks >= max_clicks:
                truncated = True
                break
            seen_requests.add(ajax_url)
            if delay_s:
                sleep(delay_s)
            try:
                response = get(ajax_url, {"Wicket-Ajax": "true", "Wicket-Ajax-BaseURL": "info.0", "Accept": "text/xml"})
            except Exception:
                truncated = True
                break
            clicks += 1
            fragments, valid = _ajax_fragments(response)
            if not valid:
                truncated = True
                break
            added = []
            for fragment in fragments:
                added.extend(_home_records(fragment, self.home_url))
            if not added:
                # Empty/invalid page is not proof of end of archive.
                truncated = True
                break
            for row in added:
                by_id.setdefault(row["id"], row)
            previous = " ".join(fragments)
        # Document detail pages expose a creation date and the official PDF.
        # Failed detail pages are a coverage gap, but do not discard board rows.
        for row in list(by_id.values()):
            try:
                detail = get(row["url"])
            except Exception:
                truncated = True
                continue
            row.update(_document_metadata(detail, row["url"]))
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
