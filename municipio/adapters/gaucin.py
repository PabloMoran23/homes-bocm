"""Public Gaucín municipal notice board hosted by Diputación de Málaga."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.malaga.es/gaucin/tablon-de-anuncios/"
HOST = "sede.malaga.es"
MAX_PAGES = 100
USER_AGENT = "homes-municipio-gaucin/1.0"


def _iso_date(value: str) -> str | None:
    value = " ".join(value.split())
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _labelled(cell: Any) -> str:
    text = " ".join(cell.stripped_strings)
    return re.sub(r"^(?:FECHA|T[IÍ]TULO|UNIDAD TRAMITADORA|DESCRIPCI[ÓO]N)\s*:\s*", "", text, flags=re.I).strip()


def _mentioned_period(description: str) -> tuple[str | None, str | None]:
    match = re.search(r"\bDEL\s+(\d{1,2}[-/]\d{1,2}[-/]\d{4})\s+AL\s+(\d{1,2}[-/]\d{1,2}[-/]\d{4})", description, re.I)
    if not match:
        return None, None
    return _iso_date(match.group(1).replace("-", "/")), _iso_date(match.group(2).replace("-", "/"))


def parse_board_page(page: str, page_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one municipal board page and any explicit next-page link."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.grid")
    if table is None:
        raise ValueError(f"La respuesta no contiene el tablón oficial: {page_url}")
    rows: list[dict[str, Any]] = []
    for tr in table.select("tr"):
        item = tr.select_one('input[name="ID"]')
        if item is None:
            continue
        record_id = str(item.get("value") or "").strip()
        if not record_id:
            continue
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 4:
            continue
        published = _iso_date(_labelled(cells[0]))
        title = _labelled(cells[1])
        unit = _labelled(cells[2])
        description = _labelled(cells[3])
        if not title:
            continue
        stable_id = "gaucin-board-" + hashlib.sha256(record_id.encode("utf-8")).hexdigest()[:20]
        period_start, period_end = _mentioned_period(description)
        record = {
            "id": stable_id,
            "fuente": "tablon_municipal_gaucin",
            "documento_id": record_id,
            "url": page_url,
            "source_url": page_url,
            "titulo": title,
            "fecha_publicacion": published,
            "unidad_tramitadora": unit or None,
            "descripcion": description or None,
            # The source list has no category, procedure, or expediente columns.
            "categoria": None,
            "procedimiento": None,
            "expediente": None,
            "adjuntos": [],
        }
        if period_start:
            record["periodo_desde"] = period_start
            record["periodo_hasta"] = period_end
        rows.append(record)

    next_link = soup.select_one('a[rel="next"][href], a.next[href], a.siguiente[href]')
    if next_link is None:
        next_link = next((a for a in soup.select("a[href]")
                          if " ".join(a.stripped_strings).casefold() in {"siguiente", "next", "›", "»"}), None)
    next_url = urljoin(page_url, str(next_link["href"])) if next_link and next_link.get("href") else None
    if next_url and urlparse(next_url).netloc.casefold() != HOST:
        raise ValueError("El enlace de paginación sale del host oficial")
    return rows, next_url


def read_board(board_url: str, *, fetch: Callable[[str], str] | None = None,
               max_pages: int = MAX_PAGES) -> BoardResult:
    """Read all pages explicitly linked by the official municipal board."""
    if urlparse(board_url).scheme != "https" or urlparse(board_url).netloc.casefold() != HOST:
        raise ValueError(f"URL del tablón oficial no válida: {board_url}")
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    def get(url: str) -> str:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        if urlparse(response.url).netloc.casefold() != HOST:
            raise ValueError("Redirección fuera de la sede oficial")
        return response.text

    fetch_page = fetch or get
    current: str | None = board_url
    visited: set[str] = set()
    records: dict[str, dict[str, Any]] = {}
    truncated = False
    pages = 0
    while current:
        if current in visited:
            truncated = True
            break
        if pages >= max_pages:
            truncated = True
            break
        visited.add(current)
        try:
            page = fetch_page(current)
            page_rows, next_url = parse_board_page(page, current)
            if pages == 0 and not page_rows and not re.search(
                r"no\s+(?:existen|hay)\s+anuncios|no\s+se\s+han\s+encontrado\s+anuncios",
                BeautifulSoup(page, "html.parser").get_text(" ", strip=True), re.I,
            ):
                raise ValueError("El tablón no confirma que la lista esté vacía")
        except Exception:
            if pages == 0:
                raise
            truncated = True
            break
        pages += 1
        for row in page_rows:
            records.setdefault(row["id"], row)
        current = next_url
    return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, pages - 1), truncated=truncated)


class GaucinAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
