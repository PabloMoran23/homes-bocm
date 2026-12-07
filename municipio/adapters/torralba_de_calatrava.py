"""Readers for Torralba de Calatrava's official municipal notice boards."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

MUNICIPAL_BOARD = "https://www.torralbadecalatrava.es/ayuntamiento/tabl%C3%B3n-de-anuncios"
DIPUTACION_BOARD = "https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=046"
MUNICIPAL_HOME = "https://torralbadecalatrava.dipucr.es/"
REPOSITORY = "https://sedescr.dipucr.es/contenido/general/etablon/repositorio/046/"
_MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
           "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}
_DATE = re.compile(r"\b(\d{1,2})\s+([A-Z][a-z]{2})\s+(\d{4})\b")
_DATE_ES = re.compile(r"\b(\d{1,2})\s+([A-Za-zÁÉÍÓÚáéíóú]+)\s+(\d{4})\b", re.I)
_MONTHS_ES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
              "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
              "octubre": 10, "noviembre": 11, "diciembre": 12}
_PAGES = re.compile(r"Página\s+(\d+)\s+de\s+(\d+)", re.I)


def _iso_date(value: str) -> str | None:
    match = _DATE.search(value)
    if match and match.group(2) in _MONTHS:
        day, month, year = int(match.group(1)), _MONTHS[match.group(2)], int(match.group(3))
    else:
        match = _DATE_ES.search(value)
        if not match or match.group(2).lower() not in _MONTHS_ES:
            return None
        day, month, year = int(match.group(1)), _MONTHS_ES[match.group(2).lower()], int(match.group(3))
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_municipal_archive(page: str, page_url: str) -> tuple[list[dict], int | None]:
    """Parse one official Joomla notice archive page and its published page count."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict] = {}
    for row in soup.select("tr.cat-list-row0, tr.cat-list-row1"):
        anchor = row.select_one("td.list-title a[href]")
        if anchor is None:
            continue
        href = anchor.get("href", "")
        title = anchor.get_text(" ", strip=True)
        if not title or not href:
            continue
        target = urljoin(page_url, href)
        parsed = urlparse(target)
        if parsed.hostname not in {"www.torralbadecalatrava.es", "torralbadecalatrava.es"}:
            continue
        if "/ayuntamiento/tabl" not in parsed.path.lower() or "start=" in parsed.query:
            continue
        # Listing entries link to an individual article and expose the date beside the link.
        date_cell = row.select_one("td.list-date")
        date_text = date_cell.get_text(" ", strip=True) if date_cell else ""
        published = _iso_date(date_text)
        key_source = parsed.path + ("?" + parsed.query if parsed.query else "")
        key = "torralba-web-" + hashlib.sha256(key_source.encode()).hexdigest()[:20]
        rows[key] = {
            "id": key, "fuente": "ayuntamiento_web", "sede": "www.torralbadecalatrava.es",
            "titulo": title, "url": target, "fecha_publicacion": published,
            "descripcion": "", "categoria": "", "procedimiento": "",
            "adjuntos": [], "pagina_listado": page_url,
        }
    total = None
    match = _PAGES.search(soup.get_text(" ", strip=True))
    if match:
        total = int(match.group(2))
    return list(rows.values()), total


def parse_diputacion_board(page: str) -> list[dict]:
    """Parse a page from the dedicated eTablon mirror (entity 046)."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.find(id="j_id20:tabla_publicaciones")
    if table is None:
        raise ValueError("eTablon response has no publications table")
    records: dict[str, dict] = {}
    for row in table.select("tbody tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 5:
            continue
        anchor = cells[0].select_one("a.publicacion")
        if anchor is None:
            continue
        title = anchor.get_text(" ", strip=True)
        description = cells[1].get_text(" ", strip=True)
        origin = cells[2].get_text(" ", strip=True)
        category = cells[3].get_text(" ", strip=True)
        vigencia = cells[4].get_text(" ", strip=True)
        matches = list(_DATE.finditer(vigencia))
        dates = []
        for item in matches:
            dates.append(_iso_date(item.group(0)))
        onclick = anchor.get("onclick", "")
        file_match = re.search(r"nombreArchivo['\"]\s*:\s*['\"]([^'\"]+)['\"]", onclick)
        filename = file_match.group(1) if file_match else ""
        file_id = filename.rsplit(".", 1)[0] if filename else ""
        url = urljoin(REPOSITORY, filename) if filename else DIPUTACION_BOARD
        identity = file_id or hashlib.sha256((title + "|" + url).encode()).hexdigest()[:20]
        key = "torralba-etablon-" + identity
        records[key] = {
            "id": key, "fuente": "etablon_dipucr", "sede": "etablon.dipucr.es",
            "documento_id": file_id or None, "archivo": filename or None,
            "titulo": title, "url": url, "url_listado": DIPUTACION_BOARD,
            "descripcion": description, "origen": origin, "categoria": category,
            "fecha_publicacion": dates[0] if dates else None,
            "fecha_fin": dates[1] if len(dates) > 1 else None,
            "vigencia": vigencia, "procedimiento": "", "adjuntos": [url] if filename else [],
        }
    if not records and not soup.select_one(".rich-table"):
        raise ValueError("eTablon response is not a publications listing")
    return list(records.values())


class TorralbaDeCalatravaAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the municipal Joomla archive and its Diputación-hosted eTablon."""

    def __init__(self, slug: str = "torralba-de-calatrava", config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.torralbadecalatrava.es")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "homes-municipio-torralba/1.0 (public notice capture)"})
        self.evidence_dir = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None

    def _save_evidence(self, name: str, body: str) -> None:
        if self.evidence_dir:
            self.evidence_dir.mkdir(parents=True, exist_ok=True)
            (self.evidence_dir / name).write_text(body, encoding="utf-8")

    def read_anuncios(self, board_url: str) -> BoardResult:
        pages = [board_url or MUNICIPAL_BOARD]
        announcements: dict[str, dict] = {}
        errors: list[str] = []
        visited: list[str] = []
        clicks = 0

        # The municipal website exposes a paginated archive (10 entries per page).
        first_page = pages[0]
        try:
            response = self.session.get(first_page, timeout=30)
            clicks += 1
            visited.append(response.url)
            self._save_evidence("municipal-archive-page-1.html", response.text)
            response.raise_for_status()
            rows, total = parse_municipal_archive(response.text, response.url)
            for record in rows:
                announcements[record["id"]] = record
            soup = BeautifulSoup(response.text, "html.parser")
            starts = sorted({int(m.group(1)) for a in soup.select("a[href]")
                             if (m := re.search(r"(?:\?|&)start=(\d+)", a.get("href", "")))})
            if total and total > 1:
                # Joomla's numeric pager exposes only a window of page links. Visit
                # every offset implied by its published total, including hidden pages.
                starts = sorted(set(starts) | set(range(10, total * 10, 10)))
            for start in starts:
                url = first_page + ("&" if "?" in first_page else "?") + f"start={start}"
                response = self.session.get(url, timeout=30)
                clicks += 1
                visited.append(response.url)
                self._save_evidence(f"municipal-archive-page-{start // 10 + 1}.html", response.text)
                response.raise_for_status()
                rows, _ = parse_municipal_archive(response.text, response.url)
                for record in rows:
                    announcements[record["id"]] = record
        except Exception as exc:  # noqa: BLE001 - retain rows from other official source
            errors.append(f"municipal_archive: {type(exc).__name__}: {exc}")

        # This is the municipality's own board on Diputación infrastructure, not the general BOP.
        try:
            response = self.session.get(DIPUTACION_BOARD, timeout=30, verify=False)
            clicks += 1
            visited.append(response.url)
            self._save_evidence("dipucr-etablon.html", response.text)
            response.raise_for_status()
            for record in parse_diputacion_board(response.text):
                announcements.setdefault(record["id"], record)
            # The board explicitly offers a historical view. Follow its public
            # JSF control with the same read-only session; retain the initial list
            # if the historical action cannot be resolved.
            soup = BeautifulSoup(response.text, "html.parser")
            form = soup.select_one("form#j_id20")
            if soup.select_one("a.enlace_historico") and form:
                form_data = {item.get("name"): item.get("value", "")
                             for item in form.select("input[name]")}
                form_data["j_id20:j_id47"] = "j_id20:j_id47"
                history = self.session.post(response.url, data=form_data, timeout=30, verify=False,
                                             headers={"Referer": response.url})
                clicks += 1
                self._save_evidence("dipucr-etablon-history-response.html", history.text)
                history.raise_for_status()
                historic_rows = parse_diputacion_board(history.text)
                new_rows = [record for record in historic_rows if record["id"] not in announcements]
                for record in historic_rows:
                    announcements.setdefault(record["id"], record)
                if not new_rows:
                    errors.append("etablon_history: public 'Ver Histórico' control returned no additional rows")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"etablon: {type(exc).__name__}: {exc}")

        self.last_capture = {"visited": visited, "errors": errors, "pages_requested": clicks}
        if self.evidence_dir:
            self._save_evidence("capture-log.json", json.dumps(self.last_capture, ensure_ascii=False, indent=2))
        return BoardResult(board_url=board_url or MUNICIPAL_BOARD,
                           anuncios=list(announcements.values()), clicks=clicks,
                           truncated=bool(errors))

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No reliable municipal planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
