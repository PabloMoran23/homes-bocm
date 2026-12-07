"""Public Albesa notice board reader and empty planning/licence adapter."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://albesa.eadministracio.cat/board"
_DATE = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*$")
_COLUMNS = {
    "class_name": "titulo",
    "class_folderCode": "expediente",
    "class_folderName": "procedimiento",
    "class_boardCategory": "categoria",
    "class_description": "descripcion",
    "class_dateFrom": "fecha_publicacion",
    "class_startDate": "fecha_publicacion",
    "class_endDate": "fecha_fin",
    "class_dateTo": "fecha_fin",
}


def _iso(value: str) -> str | None:
    match = _DATE.match(value)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_board_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None, bool]:
    """Return notices, next page URL and whether a board table was confirmed."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.AdvertisementBoardListPanel")
    if table is None:
        return [], None, False

    notices: list[dict[str, Any]] = []
    for row in table.select("tr"):
        cells = {key: cell.get_text(" ", strip=True) for key, cell in
                 ((cell.get("class", [""])[0], cell) for cell in row.select("td[class]"))}
        title_cell = row.select_one("td.class_name")
        link = title_cell.select_one("a[href]") if title_cell else None
        if not title_cell or not link:
            continue
        title = link.get("title") or link.get_text(" ", strip=True)
        source_url = urljoin(page_url, link["href"])
        match = re.search(r"/preview-document/([0-9a-f-]{36})(?:$|[?#])", urlparse(source_url).path + ("?" + urlparse(source_url).query if urlparse(source_url).query else ""), re.I)
        if not match:
            # Do not silently drop a row if the platform changes its document URL.
            identity = hashlib.sha256(source_url.encode("utf-8")).hexdigest()[:24]
        else:
            identity = match.group(1).lower()
        record: dict[str, Any] = {
            "id": f"albesa-gestiona-{identity}",
            "fuente": "gestiona",
            "sede": urlparse(source_url).netloc,
            "documento_id": match.group(1).lower() if match else None,
            "url": source_url,
            "fuente_url": page_url,
            "titulo": title,
        }
        for css, key in _COLUMNS.items():
            value = cells.get(css, "")
            if value and not record.get(key):
                record[key] = value
        for key in ("fecha_publicacion", "fecha_fin"):
            if record.get(key):
                record[key] = _iso(record[key])
        notices.append(record)

    next_url = None
    for anchor in soup.select("a[rel~=next][href], a.pagination-next[href], a[aria-label]"):
        label = " ".join([anchor.get_text(" ", strip=True), str(anchor.get("aria-label") or "")]).lower()
        if (
            (anchor.get("rel") and "next" in anchor.get("rel"))
            or (anchor.get("class") and "pagination-next" in anchor.get("class"))
            or any(word in label for word in ("next", "siguiente", "següent"))
        ):
            candidate = urljoin(page_url, anchor["href"])
            if urlparse(candidate).netloc == urlparse(page_url).netloc:
                next_url = candidate
                break
    return notices, next_url, True


def read_board(
    board_url: str,
    *,
    session: Any | None = None,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = 100,
) -> BoardResult:
    """Read all currently exposed board pages; failures preserve collected rows."""
    client = session or requests.Session()
    if fetch is None:
        client.headers.update({"User-Agent": "homes-municipio-albesa/1.0"})

        def fetch(url: str) -> str:
            response = client.get(url, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).netloc != urlparse(board_url).netloc:
                raise ValueError(f"Unexpected board redirect: {response.url}")
            return response.text

    by_id: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    current: str | None = board_url
    pages = 0
    truncated = False
    while current:
        if current in seen:
            truncated = True
            break
        if pages >= max_pages:
            truncated = True
            break
        seen.add(current)
        try:
            html = fetch(current)
        except Exception:
            truncated = True
            break
        rows, next_url, confirmed = parse_board_page(html, current)
        if not confirmed:
            truncated = True
            break
        pages += 1
        for row in rows:
            by_id.setdefault(row["id"], row)
        current = next_url
    return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, pages - 1), truncated=truncated)


class AlbesaAyuntamientoAdapter(AyuntamientoAdapter):
    """Albesa eadministracio board; no verified project or licence register."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://albesa.eadministracio.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
