"""Public municipal notice board for Alozaina (Diputación de Málaga hosted)."""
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

BOARD_URL = "https://sede.malaga.es/alozaina/tablon-de-anuncios/"
BOARD_HOST = "sede.malaga.es"
USER_AGENT = "homes-municipio-alozaina/1.0"
DATE_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def _iso(value: str) -> str | None:
    match = DATE_RE.search(value or "")
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _text(cell: Any) -> str:
    return re.sub(r"\s+", " ", cell.get_text(" ", strip=True))


def _field_text(cell: Any, label: str) -> str:
    value = _text(cell)
    return re.sub(rf"^{re.escape(label)}\s*", "", value, flags=re.I).strip()


def parse_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None, bool]:
    """Return all notice cards, the official next-page URL, and list presence."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.card-list-table")
    if table is None:
        return [], None, False

    rows: list[dict[str, Any]] = []
    for row in table.find_all("tr", recursive=False):
        if "listado de anuncios disponibles" not in str(row).lower():
            continue
        cells = row.find_all("td", recursive=False)
        if len(cells) < 5:
            continue
        record_form = row.select_one("form[id^='form_']")
        identifier = record_form.select_one("input[name='ID']") if record_form else None
        published_date = _field_text(cells[0], "FECHA:")
        title = _field_text(cells[1], "TÍTULO:")
        if not title:
            continue
        source_id = identifier.get("value", "").strip() if identifier else ""
        stable_identity = source_id or "|".join((published_date, title, _field_text(cells[3], "DESCRIPCIÓN:")))
        record_id = "alozaina-sede-malaga-" + hashlib.sha256(stable_identity.encode()).hexdigest()[:20]
        rows.append({
            "id": record_id,
            "fuente": "tablon_municipal",
            "sede": BOARD_HOST,
            "documento_id": source_id or None,
            "url": page_url,
            "titulo": title,
            "fecha_publicacion": _iso(published_date),
            "unidad_tramitadora": _field_text(cells[2], "UNIDAD TRAMITADORA:") or None,
            "descripcion": _field_text(cells[3], "DESCRIPCIÓN:") or None,
            "categoria": None,
            "procedimiento": None,
            "adjuntos": [],
        })

    next_url = None
    for anchor in soup.select("a[rel~='next'], .pagination a[href], .pager a[href]"):
        label = " ".join((anchor.get_text(" ", strip=True), str(anchor.get("aria-label") or ""))).lower()
        if anchor.get("rel") == ["next"] or any(word in label for word in ("siguiente", "next", "›", "»")):
            target = urljoin(page_url, anchor["href"])
            if urlparse(target).scheme in ("http", "https") and urlparse(target).netloc == BOARD_HOST:
                next_url = target
                break
    confirmed_empty = re.search(
        r"no se han encontrado (?:anuncios|resultados|elementos)|no hay anuncios publicados",
        soup.get_text(" ", strip=True),
        re.I,
    )
    return rows, next_url, bool(rows or confirmed_empty)


def read_board(
    board_url: str = BOARD_URL,
    *,
    session: Any | None = None,
    fetch_page: Callable[[str], str] | None = None,
    max_pages: int = 100,
) -> BoardResult:
    """Capture the full official listing and public attachment metadata."""
    if urlparse(board_url).netloc != BOARD_HOST:
        raise ValueError(f"URL fuera de la sede oficial esperada: {board_url}")
    client = session or requests.Session()
    if fetch_page is None:
        def fetch_page(url: str) -> str:
            response = client.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            return response.text

    notices: dict[str, dict[str, Any]] = {}
    visited: set[str] = set()
    pages: dict[str, str] = {}
    current: str | None = board_url
    truncated = False
    clicks = 0
    while current:
        if current in visited or clicks >= max_pages:
            truncated = True
            break
        visited.add(current)
        try:
            page = fetch_page(current)
        except Exception:
            if not notices:
                raise
            truncated = True
            break
        pages[current] = page
        page_rows, next_url, has_listing = parse_page(page, current)
        if not has_listing:
            if notices:
                truncated = True
                break
            raise ValueError(f"La respuesta no contiene el tablón oficial: {current}")
        for notice in page_rows:
            notices.setdefault(notice["id"], notice)
        if next_url:
            if next_url in visited or clicks + 1 >= max_pages:
                truncated = True
                break
            clicks += 1
        current = next_url

    # The source provides attachments via its public AJAX endpoint; documents
    # are represented as official POST download links with the source token.
    for notice in notices.values():
        source_id = notice.get("documento_id")
        if not source_id:
            continue
        soup = BeautifulSoup(pages[notice["url"]], "html.parser")
        form = soup.find("form", id=f"form_{source_id}")
        if form is None:
            continue
        token_input = form.find("input", id=f"ID_TKN{source_id}")
        if not token_input:
            continue
        api_url = urljoin(notice["url"], "obtener_docs.php")
        try:
            response = client.post(
                api_url,
                data={"ID": source_id, "ID_TKN": token_input.get("value", "")},
                headers={"User-Agent": USER_AGENT, "Referer": notice["url"], "X-Requested-With": "XMLHttpRequest"},
                timeout=30,
            )
            response.raise_for_status()
            documents = response.json()
            if not isinstance(documents, list):
                raise ValueError("La respuesta de adjuntos no es una lista")
        except Exception:
            truncated = True
            continue
        for document in documents:
            if not document.get("DOC_NUM"):
                continue
            notice["adjuntos"].append({
                "nombre": document.get("NOM"),
                "nombre_archivo": document.get("NOM_FCH"),
                "fecha_documento": _explicit_datetime(document.get("FEC")),
                "documento_id": str(document["DOC_NUM"]),
                "url": urljoin(notice["url"], "/alozaina/process.php?p=getDocumentProcessFile_DOC&t=0000"),
                "metodo": "POST",
                "token": document.get("DOC_TKN"),
            })

    return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=clicks, truncated=truncated)


def _explicit_datetime(value: str | None) -> str | None:
    """Normalize a documented day while retaining its ISO date only."""
    if not value:
        return None
    return _iso(value)


class AlozainaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return _disabled_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return _disabled_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return _disabled_licences(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return _disabled_licences(out_jsonl)


def _disabled_projects(out_jsonl: Path) -> dict[str, Any]:
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    out_jsonl.write_text("", encoding="utf-8")
    return {"count": 0, "disabled": True, "reason": "No se verificó un feed oficial municipal de proyectos urbanísticos con inventario público capturable."}


def _disabled_licences(out_jsonl: Path) -> dict[str, Any]:
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    out_jsonl.write_text("", encoding="utf-8")
    return {"count": 0, "disabled": True, "reason": "No se verificó un registro público municipal de licencias concedidas."}
