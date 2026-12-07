"""Public Sedipualba notice board reader for Híjar."""
from __future__ import annotations

import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://hijar.sedipualba.es/tablondeanuncios/"
ACTIVE_URL = urljoin(BOARD, "default.aspx")
ARCHIVE_URL = ACTIVE_URL + "?pub=false"
PAGE_SELECT = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
DATE_RANGE = re.compile(r"(\d{1,2}/\d{1,2}/\d{4})(?:\s*-\s*(\d{1,2}/\d{1,2}/\d{4}))?")
USER_AGENT = "homes-municipio-hijar-anuncios/1.0"


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_list(html: str, list_url: str) -> tuple[list[dict[str, Any]], int | None]:
    """Parse one Sedipualba list page, retaining all source rows without filters."""
    soup = BeautifulSoup(html, "html.parser")
    records: list[dict[str, Any]] = []
    for row in soup.select("tr.clickable"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        cells = row.find_all("td", recursive=False)
        if not link or len(cells) < 3:
            continue
        href = urljoin(list_url, link["href"])
        if urlparse(href).hostname != "hijar.sedipualba.es":
            continue
        match = re.search(r"[?&]id=(\d+)", href)
        if not match:
            continue
        title = cells[-1].get_text(" ", strip=True)
        raw_dates = cells[1].get_text(" ", strip=True)
        date_match = DATE_RANGE.search(raw_dates)
        rec: dict[str, Any] = {
            "id": f"sedipualba-hijar-{match.group(1)}",
            "fuente": "sedipualba_hijar",
            "documento_id": match.group(1),
            "codigo_anuncio": match.group(1),
            "url": href,
            "url_lista": list_url,
            "titulo": title,
            "fecha_publicacion": _iso(date_match.group(1)) if date_match else None,
            "fecha_fin": _iso(date_match.group(2)) if date_match and date_match.group(2) else None,
        }
        records.append(rec)
    page_select = soup.find("select", attrs={"name": PAGE_SELECT})
    page_count = len(page_select.select("option")) if page_select else None
    return records, page_count


def _form_data(html: str, page: int) -> dict[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    form = soup.find("form")
    if not form:
        raise ValueError("Sedipualba notice archive has no public form")
    data = {
        str(item["name"]): str(item.get("value") or "")
        for item in form.select('input[type="hidden"][name]')
    }
    data[PAGE_SELECT] = str(page)
    return data


def _detail_fields(html: str, detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    start = re.search(r"Expuesto actualmente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    sello = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})(?:\s+(\d{1,2}:\d{2}))?", text, re.I)
    code = re.search(r"Código de anuncio:\s*(\d+)", text, re.I)
    files = []
    for a in soup.select('a[href*="documento.aspx"]'):
        href = urljoin(detail_url, a["href"])
        if urlparse(href).hostname == "hijar.sedipualba.es":
            files.append({"titulo": a.get_text(" ", strip=True) or "Documento del anuncio", "url": href})
    result: dict[str, Any] = {"adjuntos": files}
    if start:
        result["fecha_publicacion"] = _iso(start.group(1))
    if sello:
        result["sello_tiempo"] = _iso(sello.group(1)) + (f" {sello.group(2)}" if sello.group(2) else "")
    if code:
        result["codigo_anuncio"] = code.group(1)
    return result


class HijarAyuntamientoAdapter(AyuntamientoAdapter):
    """Read current and archived official Híjar board notices."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self._get: Callable[..., Any] = requests.get

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        announcements: dict[str, dict[str, Any]] = {}
        pages_visited: list[str] = []
        truncated = False
        clicks = 0
        evidence_dir = self.config.get("evidence_dir")
        evidence_path = Path(evidence_dir) / "hijar" if evidence_dir else None
        if evidence_path:
            evidence_path.mkdir(parents=True, exist_ok=True)

        def preserve(name: str, content: str) -> None:
            if evidence_path:
                (evidence_path / name).write_text(content, encoding="utf-8")

        delay = float(self.config.get("request_delay_s", 0.1))
        for list_url, paginated in ((ACTIVE_URL, False), (ARCHIVE_URL, True)):
            try:
                response = session.get(list_url, timeout=30)
                response.raise_for_status()
                page_html = response.text
                pages_visited.append(list_url)
                preserve("active-list.html" if not paginated else "archive-page-01.html", page_html)
                rows, page_count = parse_list(page_html, list_url)
                if paginated and page_count is None:
                    raise ValueError("archive page count is missing")
                page_total = page_count or 1
                for page_number in range(page_total):
                    if page_number:
                        if delay:
                            time.sleep(delay)
                        response = session.post(list_url, data=_form_data(page_html, page_number), timeout=30)
                        response.raise_for_status()
                        page_html = response.text
                        clicks += 1
                        pages_visited.append(f"{list_url} [page={page_number + 1}]")
                        preserve(f"archive-page-{page_number + 1:02d}.html", page_html)
                        rows, _ = parse_list(page_html, list_url)
                    if not rows and page_number:
                        truncated = True
                        break
                    for row in rows:
                        announcements.setdefault(row["id"], row)
            except Exception:
                truncated = True
                continue

        # Fetch each public detail page for source metadata and attachment links.
        for row in announcements.values():
            try:
                if delay:
                    time.sleep(delay)
                response = session.get(row["url"], timeout=30)
                response.raise_for_status()
                pages_visited.append(row["url"])
                preserve(f"notice-{row['documento_id']}.html", response.text)
                row.update(_detail_fields(response.text, row["url"]))
            except Exception:
                truncated = True
        self.pages_visited = pages_visited
        return BoardResult(board_url=board_url, anuncios=list(announcements.values()),
                           clicks=clicks, truncated=truncated)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)
