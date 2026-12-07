"""Artziniega public notices, using the official BOTHA municipal search archive.

The advertised eXperta board currently returns HTTP 404. BOTHA's official
archive is queried as a fallback and filtered by its issuer hierarchy; because
that archive cannot replace the active board, captures remain truncated.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from html import unescape
from typing import Any, Callable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://udalenegoitza.araba.eus/experta/artziniega"
SEARCH_URL = "https://www.araba.eus/botha/Busquedas/SGBO5016.aspx?Idi=es"
RESULT_BASE = "https://www.araba.eus/botha/Busquedas/"
CITY_ISSUER = "AYUNTAMIENTO DE ARTZINIEGA"
USER_AGENT = "homes-municipio-anuncios/1.0 (Artziniega public archive)"
DATE_RE = re.compile(r"(\d{1,2})-(\d{1,2})-(\d{4})")


def _text(node: Any) -> str:
    return " ".join(unescape(node.get_text(" ", strip=True)).split()) if node else ""


def _iso_date(value: str) -> str | None:
    match = DATE_RE.search(value or "")
    if not match:
        return None
    try:
        return datetime.strptime(match.group(0), "%d-%m-%Y").date().isoformat()
    except ValueError:
        return None


def parse_search_page(page: str) -> tuple[list[dict[str, Any]], bool, int | None]:
    """Return only Artziniega issuer rows, plus next-page and total indicators."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for tr in soup.select("tr"):
        link = tr.select_one('a[id*="lnkHtml1"][href]')
        if not link:
            continue
        issuer = _text(tr.select_one('[id*="lblTitSeccionnn"]'))
        if CITY_ISSUER not in issuer.upper():
            continue
        href = urljoin(RESULT_BASE, link["href"])
        query = re.search(r"File=([^&]+)", href)
        path = unescape(query.group(1)) if query else ""
        bulletin = re.search(r"/(\d{4})/(\d{1,3})/\d{4}_\d{1,3}_(\d{5})_C\.xml", path)
        if not bulletin:
            continue
        year, issue, notice_number = bulletin.groups()
        date_text = _text(tr.select_one('[id*="lblFecha"]'))
        bulletin_label = _text(tr.select_one('[id*="lblAnuBoletin2"]'))
        title = _text(link)
        pdf = tr.select_one('a[href$="_C.pdf"]')
        pdf_url = urljoin(RESULT_BASE, pdf["href"]) if pdf else None
        notice_id = f"botha-artziniega-{year}-{int(issue):03d}-{notice_number}"
        rows.append({
            "id": notice_id,
            "fuente": "botha_artziniega_archive",
            "documento_id": f"{year}/{int(issue):03d}/{notice_number}",
            "boletin": bulletin_label or f"BOTHA {year}-{int(issue):03d}",
            "titulo": title,
            "fecha_publicacion": _iso_date(date_text),
            "categoria": "Municipios",
            "procedimiento": " / ".join((
                "Administración Local del Territorio Histórico de Álava", "Municipios", CITY_ISSUER,
            )),
            "url": href,
            "url_documento": pdf_url,
            "adjuntos": ([{"titulo": "PDF oficial BOTHA", "url": pdf_url}] if pdf_url else []),
        })
    text = _text(soup)
    total_match = re.search(r"Total anuncios encontrados:\s*(\d+)", text, re.I)
    next_button = soup.select_one('input[name="btnSiguiente1"]')
    # ASP.NET leaves a next button even on the last page only when it is usable.
    next_enabled = bool(next_button and not next_button.has_attr("disabled"))
    return rows, next_enabled, int(total_match.group(1)) if total_match else None


def parse_notice_page(page: str) -> str:
    soup = BeautifulSoup(page, "html.parser")
    return _text(soup.select_one("#detalle_cast"))


def collect_pages(fetch_page: Callable[[int], str], *, max_pages: int = 100) -> tuple[list[dict[str, Any]], int, bool]:
    """Collect deduplicated issuer rows through every reported archive page."""
    records: dict[str, dict[str, Any]] = {}
    seen_pages: set[tuple[str, ...]] = set()
    expected_total = None
    page_number = 0
    truncated = False
    while page_number < max_pages:
        page = fetch_page(page_number)
        rows, has_next, total = parse_search_page(page)
        if total is not None:
            expected_total = total
        key = tuple(row["id"] for row in rows)
        if key in seen_pages:
            truncated = True
            break
        seen_pages.add(key)
        for row in rows:
            records.setdefault(row["id"], row)
        page_number += 1
        if not has_next:
            break
    else:
        truncated = True
    return list(records.values()), page_number, truncated


def _input_state(soup: BeautifulSoup) -> dict[str, str]:
    return {
        node["name"]: node.get("value", "")
        for node in soup.select('input[type="hidden"][name]')
    }


class ArtziniegaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://artziniegakoudala.eus")
        self.board_gap = ""

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        try:
            board = session.get(board_url, timeout=30)
            board.raise_for_status()
            self.board_gap = (
                f"HTTP {board.status_code}; no active eSede parser is configured, "
                "so only the BOTHA archive fallback can be read"
            )
        except requests.RequestException as exc:
            self.board_gap = f"{type(exc).__name__}: {exc}"

        first = session.get(SEARCH_URL, timeout=30)
        first.raise_for_status()
        form = BeautifulSoup(first.text, "html.parser")
        initial = _input_state(form)
        initial.update({"tbAnuncio": "Artziniega", "ddlSeccion1": "2", "btnBuscar": "Buscar"})
        search = session.post(SEARCH_URL, data=initial, timeout=30)
        search.raise_for_status()
        search_pages: list[str] = [search.text]

        def fetch_page(page_number: int) -> str:
            if page_number < len(search_pages):
                return search_pages[page_number]
            current = BeautifulSoup(search_pages[-1], "html.parser")
            data = _input_state(current)
            button = current.select_one('input[name="btnSiguiente1"]')
            if not button or button.has_attr("disabled"):
                return search_pages[-1]
            data[button["name"]] = button.get("value", "")
            response = session.post(
                urljoin(SEARCH_URL, current.form.get("action", "SGBO5015.aspx?Idi=es")),
                data=data, timeout=30,
            )
            response.raise_for_status()
            search_pages.append(response.text)
            return response.text

        records, pages, _archive_truncated = collect_pages(fetch_page)
        for row in records:
            detail = session.get(row["url"], timeout=30)
            detail.raise_for_status()
            row["descripcion"] = parse_notice_page(detail.text)
            row["fecha"] = row["fecha_publicacion"]
            row["tablón_activo"] = board_url
            row["tablón_error"] = self.board_gap or "respuesta no verificada"
        # BOTHA is a useful official archive fallback, but cannot establish a
        # complete snapshot of the advertised eSede notice board.
        return BoardResult(
            board_url=board_url, anuncios=records, clicks=max(0, pages - 1),
            truncated=True,
        )

    @staticmethod
    def _disabled(out_jsonl: Any) -> dict[str, Any]:
        from pathlib import Path
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Any) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_licencias(self, out_jsonl: Any, state_path: Any) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Any) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_proyectos(self, out_jsonl: Any, state_path: Any) -> dict[str, Any]:
        return self._disabled(out_jsonl)
