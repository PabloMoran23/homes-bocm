"""Reader for the official Badolatosa electronic notice board."""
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

BOARD_URL = "https://sede.badolatosa.es/tablon-1.0/do/entradaPublica?ine=41014"
HOST = "sede.badolatosa.es"
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2}):(\d{2}))?$")


def _iso(value: str) -> str | None:
    match = _DATE.match(value.strip())
    if not match:
        return None
    day, month, year = (int(value) for value in match.groups()[:3])
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _table(soup: BeautifulSoup):
    return soup.select_one("table#row")


def parse_page(page: str, page_url: str) -> list[dict]:
    """Parse all notice rows from one official e-Tablón page."""
    soup = BeautifulSoup(page, "html.parser")
    table = _table(soup)
    if table is None:
        return []
    rows = []
    for tr in table.select("tbody tr"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 12:
            continue
        values = [cell.get_text(" ", strip=True) for cell in cells]
        ine, reference = values[0], values[1]
        if ine != "41014" or not reference:
            continue
        title = re.sub(r"\s+", " ", values[5]).strip()
        if not title:
            continue
        source_url = urljoin(page_url, values[3])
        if urlparse(source_url).hostname != HOST or not urlparse(source_url).path.endswith("/obtenerAnuncio"):
            continue
        stable = hashlib.sha256(f"{HOST}|{ine}|{reference}".encode()).hexdigest()[:24]
        published_text = values[7]
        published = _iso(published_text)
        expires = _iso(values[10])
        row = {
            "id": f"badolatosa-etablon-{stable}",
            "fuente": "tablon_electronico_badolatosa",
            "sede": HOST,
            "referencia": reference,
            "expediente": reference,
            "titulo": title,
            "url": source_url,
            "fecha_publicacion": published,
            "fecha_fin": expires,
            "origen": values[6] or None,
            "asunto": values[2] or None,
            "categoria": None,
            "procedimiento": None,
            "descripcion": None,
            "adjuntos": [{"titulo": title, "url": source_url}],
            "codigo_url_permanente": values[9] or None,
            "celdas_fuente": {
                "codigo_ine": ine,
                "descripcion_asunto": values[2] or None,
                "fecha_publicacion_original": published_text or None,
                "codigo_publicacion": values[11] or None,
            },
        }
        # Keep the exact displayed timestamp separately; the normalized date is
        # only populated when the source explicitly supplies a valid date.
        if published_text:
            row["fecha_publicacion_original"] = published_text
        rows.append(row)
    return rows


def _next_page(soup: BeautifulSoup, page_url: str) -> str | None:
    nav = soup.select_one(".pagelinks, .pagination, [class*=pagination], [class*=pagelink]")
    candidates = nav.select("a[href]") if nav else []
    for link in candidates:
        label = link.get_text(" ", strip=True).lower()
        if label in {">", "»", "siguiente", "next", "›"}:
            target = urljoin(page_url, link["href"])
            if urlparse(target).hostname == HOST:
                return target
    # Some displaytag variants expose page numbers as query links after the
    # table but omit a pagination class.
    if nav is None:
        for link in BeautifulSoup(str(soup), "html.parser").select("a[href]"):
            label = link.get_text(" ", strip=True).lower()
            href = link.get("href", "")
            if label in {">", "»", "siguiente", "next", "›"} and re.search(r"(?:page|pagina|d-\d+-p)\w*=", href, re.I):
                target = urljoin(page_url, href)
                if urlparse(target).hostname == HOST:
                    return target
    return None


def _page_status(soup: BeautifulSoup) -> tuple[bool, bool]:
    text = soup.get_text(" ", strip=True).lower()
    empty_confirmed = "registros: 0" in text or "no se han encontrado" in text or "no hay anuncios" in text
    all_shown = bool(re.search(r"registros:\s*\d+\s*,\s*mostrando todos", text))
    return empty_confirmed, all_shown


class BadolatosaAyuntamientoAdapter(AyuntamientoAdapter):
    """Public read-only capture from Badolatosa's dedicated e-Tablón."""

    def __init__(self, slug: str = "badolatosa", config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://badolatosa.es/es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-anuncios/1.0"})
        records: dict[str, dict] = {}
        visited: set[str] = set()
        current = board_url
        clicks = 0
        truncated = False
        while current:
            if current in visited:
                truncated = True
                break
            visited.add(current)
            try:
                response = session.get(current, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != HOST:
                    raise ValueError(f"Unexpected redirect outside official host: {response.url}")
            except Exception:
                if clicks:
                    truncated = True
                    break
                raise
            soup = BeautifulSoup(response.content, "html.parser", from_encoding="iso-8859-1")
            page_rows = parse_page(response.text, response.url)
            empty_confirmed, all_shown = _page_status(soup)
            if not page_rows and not empty_confirmed:
                if clicks:
                    truncated = True
                    break
                raise ValueError(f"{response.url}: missing official notice table or confirmed empty state")
            for row in page_rows:
                records.setdefault(row["id"], row)
            next_url = _next_page(soup, response.url)
            if next_url:
                if next_url in visited or clicks >= 99:
                    truncated = True
                    break
                current = next_url
                clicks += 1
                continue
            # An incomplete range without a usable next link means a page may
            # have been omitted; a confirmed all-results/empty state is complete.
            if not all_shown and not empty_confirmed and page_rows:
                footer = soup.get_text(" ", strip=True).lower()
                if re.search(r"registros:\s*\d+\s*,\s*mostrando", footer):
                    truncated = True
            current = None
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path):
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
