"""Official notice boards for Benabarre (Huesca)."""

from __future__ import annotations

import hashlib
import re
import time
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


GESTIONA_BOARD = "https://benabarre.sedelectronica.es/board/"
ARCHIVE_URL = "https://www.benabarre.es/tabl%C3%B3n-de-anuncios"
BANDOS_URL = "https://www.benabarre.es/sala-de-prensa"
_MONTHS = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "setiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}
_DATE = re.compile(
    r"(?:lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo),?\s+"
    r"(\d{1,2})\s+([a-záéíóú]+)\s+(\d{4})",
    re.I,
)


def _iso_spanish_date(text: str) -> str | None:
    match = _DATE.search(text)
    if not match:
        return None
    day, month, year = match.groups()
    month_number = _MONTHS.get(month.lower())
    if month_number is None:
        return None
    try:
        return date(int(year), month_number, int(day)).isoformat()
    except ValueError:
        return None


def _official_document_links(detail_html: str, detail_url: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(detail_html, "html.parser")
    docs: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        try:
            url = urljoin(detail_url, anchor["href"])
        except ValueError:
            # Some Liferay pages contain malformed navigation hrefs unrelated
            # to the notice's attachment list.
            continue
        parsed = urlparse(url)
        if parsed.hostname != "www.benabarre.es" or "/documents/" not in parsed.path:
            continue
        if not re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods)(?:/|$)", parsed.path, re.I):
            continue
        canonical = url.split("?", 1)[0]
        docs.setdefault(
            canonical,
            {"titulo": anchor.get_text(" ", strip=True), "url": canonical},
        )
    return list(docs.values())


def parse_archive_page(page_html: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse all notice cards in the municipal website's official archive page."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select('a[href*="/asset_publisher/"][href*="/content/id/"]'):
        card = anchor.find_parent(class_="card")
        if card is None:
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        detail_url = urljoin(page_url, anchor["href"])
        match = re.search(r"/content/id/(\d+)", urlparse(detail_url).path)
        if not match:
            continue
        card_text = card.get_text(" ", strip=True)
        date_text = _iso_spanish_date(card_text)
        categories = [
            node.get_text(" ", strip=True)
            for node in card.select(".card-metadata .category")
            if node.get_text(" ", strip=True)
        ]
        content_id = match.group(1)
        record = {
            "id": "benabarre-web-" + hashlib.sha256(content_id.encode()).hexdigest()[:20],
            "fuente": "benabarre.es",
            "documento_id": content_id,
            "url": detail_url,
            "titulo": title,
            "fecha_publicacion": date_text,
        }
        if categories:
            record["categoria"] = "; ".join(categories)
        rows.setdefault(content_id, record)

    next_url = None
    for anchor in soup.select('a[rel="next"][href], .pagination a[href], a.page-link[href]'):
        label = " ".join(anchor.get_text(" ", strip=True).lower().split())
        if anchor.get("rel") == ["next"] or label in {"siguiente", "next", "›", "»", "❯"}:
            target = urljoin(page_url, anchor["href"])
            if urlparse(target).hostname == "www.benabarre.es":
                next_url = target
                break
    return list(rows.values()), next_url


def _fetch_html(url: str, timeout: float = 30) -> str:
    request = Request(url, headers={"User-Agent": "homes-municipio-benabarre/1.0"})
    with urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", "replace")


class BenabarreAyuntamientoAdapter(AyuntamientoAdapter):
    """Union of the Gestiona board and the municipal website's notice archive."""

    ARCHIVE_URL = ARCHIVE_URL
    BANDOS_URL = BANDOS_URL
    GESTIONA_BOARD = GESTIONA_BOARD

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    @staticmethod
    def _read_archive(
        start_url: str,
        *,
        fetch: Callable[[str], str] = _fetch_html,
        delay_s: float = 0.0,
        max_pages: int = 100,
    ) -> tuple[list[dict[str, Any]], int, bool]:
        records: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        url: str | None = start_url
        pages = 0
        truncated = False
        while url:
            if url in visited or pages >= max_pages:
                truncated = True
                break
            visited.add(url)
            try:
                page_html = fetch(url)
            except Exception:  # noqa: BLE001 - retain rows already read and expose gap
                truncated = True
                break
            rows, next_url = parse_archive_page(page_html, url)
            pages += 1
            for record in rows:
                record_id = record["documento_id"]
                if record_id in records:
                    continue
                try:
                    detail_html = fetch(record["url"])
                    detail = BeautifulSoup(detail_html, "html.parser")
                    content = detail.select_one(".journal-content-article") or detail.select_one("article")
                    if content:
                        description = content.get_text(" ", strip=True)
                        if description:
                            record["descripcion"] = description
                    attachments = _official_document_links(detail_html, record["url"])
                    if attachments:
                        record["adjuntos"] = attachments
                except Exception:  # noqa: BLE001 - preserve list row, mark partial below
                    truncated = True
                records[record_id] = record
            if next_url and delay_s:
                time.sleep(delay_s)
            url = next_url
        return list(records.values()), pages, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read the board plus the municipal website's archive and Bandos list."""
        result = read_board(board_url)
        archive_rows: dict[str, dict[str, Any]] = {}
        archive_clicks = 0
        archive_truncated = False
        for source_url in (self.ARCHIVE_URL, self.BANDOS_URL):
            rows, pages, truncated = self._read_archive(source_url)
            archive_clicks += max(0, pages - 1)
            archive_truncated = archive_truncated or truncated
            for row in rows:
                archive_rows.setdefault(row["id"], row)
        by_id = {row["id"]: row for row in result.anuncios}
        for row in archive_rows.values():
            by_id.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=result.clicks + archive_clicks,
            truncated=result.truncated or archive_truncated,
        )
