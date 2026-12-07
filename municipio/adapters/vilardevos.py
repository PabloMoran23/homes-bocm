"""Public Vilardevós e-office notice board and planning-feed assessment."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://vilardevos.sedelectronica.gal/board"
MAX_BOARD_PAGES = 100
_DMY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_UUID = re.compile(r"/preview-document/([0-9a-f-]{36})(?:$|[?#])", re.I)


def _clean(value: str | None) -> str | None:
    value = " ".join((value or "").split())
    return value or None


def _date(value: str | None) -> str | None:
    if not value:
        return None
    found = _DMY.search(value)
    if found:
        day, month, year = (int(part) for part in found.groups())
        try:
            return date(year, month, day).isoformat()
        except ValueError:
            return None
    try:
        return date.fromisoformat(value.strip()).isoformat()
    except ValueError:
        return None


def _board_rows(page: str, page_url: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.AdvertisementBoardListPanel")
    if table is None:
        raise ValueError(f"No se encontró el listado oficial de anuncios en {page_url}")
    records: list[dict[str, Any]] = []
    for row in table.select("tr"):
        cells = {
            cell.get("class", [""])[0]: _clean(cell.get_text(" ", strip=True))
            for cell in row.select("td[class]")
            if cell.get("class")
        }
        title = cells.get("class_name")
        if not title:
            continue
        link = row.select_one('a[href*="/preview-document/"]')
        if link is None:
            raise ValueError(f"Aviso sin enlace de documento en {page_url}: {title}")
        source_url = urljoin(page_url, link.get("href", ""))
        doc_id_match = _UUID.search(urlparse(source_url).path)
        document_id = doc_id_match.group(1).lower() if doc_id_match else None
        stable_identity = document_id or "|".join(
            str(cells.get(key) or "")
            for key in ("class_folderCode", "class_name", "class_dateFrom")
        )
        row_id = "vilardevos-" + hashlib.sha256(
            f"vilardevos.sedelectronica.gal|{stable_identity}".encode("utf-8")
        ).hexdigest()[:24]
        publication = _date(cells.get("class_dateFrom"))
        records.append(
            {
                "id": row_id,
                "fuente": "vilardevos_sedelectronica",
                "sede": "vilardevos.sedelectronica.gal",
                "documento_id": document_id,
                "url": source_url,
                "url_listado": page_url,
                "titulo": title,
                "expediente": cells.get("class_folderCode"),
                "procedimiento": cells.get("class_folderName"),
                "categoria": cells.get("class_boardCategory"),
                "descripcion": cells.get("class_description"),
                "fecha_publicacion": publication,
                "adjuntos": [],
            }
        )
    return records


def _next_page(page: str, current_url: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    candidates = soup.select(
        'a[rel~="next"][href], .pagination a.next[href], '
        '.pagination a[aria-label*="seguinte" i][href], '
        '.pagination a[title*="seguinte" i][href], '
        'a[rel="next"][href]'
    )
    for link in candidates:
        target = urljoin(current_url, link.get("href", ""))
        parsed_target, parsed_current = urlparse(target), urlparse(current_url)
        if parsed_target.scheme in ("http", "https") and parsed_target.netloc == parsed_current.netloc:
            return target
    return None


def _preview_attachments(page: str, preview_url: str) -> list[str]:
    # Gestiona renders the PDF through a session-bound opaque /preview/pdf/
    # URL, which returns 403 when reused without the originating session.
    # Keep the stable public preview-document URL in ``url`` and avoid
    # publishing an attachment link that stops working after this read.
    return []


class VilardevosAyuntamientoAdapter(AyuntamientoAdapter):
    """Reader for the public notice list, retaining the source's full catalog data."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.vilardevos.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update(
            {"User-Agent": self.config.get("user_agent", "homes-municipio-vilardevos/1.0")}
        )
        first_url = board_url or BOARD_URL
        current_url = first_url
        pages_seen: set[str] = set()
        by_id: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        for page_number in range(MAX_BOARD_PAGES):
            if current_url in pages_seen:
                truncated = True
                break
            pages_seen.add(current_url)
            try:
                response = session.get(current_url, timeout=40)
                response.raise_for_status()
                page = response.text
            except requests.RequestException:
                truncated = True
                break
            try:
                rows = _board_rows(page, response.url)
            except ValueError:
                truncated = True
                break
            for record in rows:
                by_id.setdefault(record["id"], record)
            next_url = _next_page(page, response.url)
            if not next_url:
                break
            current_url = next_url
            clicks += 1
        else:
            truncated = True

        # The board links each notice to a public document preview. Capture any
        # exposed PDF/copy URLs without downloading documents or changing state.
        for record in by_id.values():
            try:
                response = session.get(record["url"], timeout=40)
                response.raise_for_status()
                record["adjuntos"] = _preview_attachments(response.text, response.url)
            except requests.RequestException:
                truncated = True
        return BoardResult(
            board_url=first_url,
            anuncios=list(by_id.values()),
            clicks=clicks,
            truncated=truncated,
        )

    def _disabled(self, output: Path, reason: str) -> dict[str, Any]:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(Path(out_jsonl), "No verified public planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(Path(out_jsonl), "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
