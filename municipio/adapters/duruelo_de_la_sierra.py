"""Official notices and planning documents for Duruelo de la Sierra."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SITE = "https://www.duruelodelasierra.es"
ACTUALIDAD = SITE + "/actualidad"
PLANNING = SITE + "/normas-urbanisticas"
BOARD = "https://duruelodelasierra.sedelectronica.es/board/"
UA = "homes-municipio-duruelo/1.0"


def _stable_id(kind: str, *parts: str) -> str:
    raw = "|".join(unicodedata.normalize("NFKC", p or "").strip().casefold() for p in parts)
    return f"duruelo-{kind}-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _iso_date(value: str) -> str | None:
    value = " ".join((value or "").split())
    for fmt in ("%A, %d de %B de %Y", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    # Month names are Spanish; normalize the known listing format.
    m = re.search(r"(?:lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo),?\s*(\d{1,2}) de ([a-záéíóú]+) de (\d{4})", value, re.I)
    months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
              "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
    if m and m.group(2).casefold() in months:
        try:
            return datetime(int(m.group(3)), months[m.group(2).casefold()], int(m.group(1))).date().isoformat()
        except ValueError:
            return None
    return None


def parse_actualidad(html: str, page_url: str) -> tuple[list[dict], list[int], list[int]]:
    """Parse one official news/archive page and its available pagination links."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for item in soup.select(".noticias-item"):
        a = item.select_one(".title a[href]")
        if not a:
            continue
        title = a.get_text(" ", strip=True)
        url = urljoin(page_url, a["href"])
        if urlparse(url).hostname != urlparse(SITE).hostname or not urlparse(url).path.startswith("/actualidad/"):
            continue
        date_node = item.select_one(".created, .fecha, .date, .views-field-created")
        date = _iso_date(date_node.get_text(" ", strip=True) if date_node else "")
        rows.append({
            "id": _stable_id("notice", url),
            "fuente": "web_municipal_actualidad",
            "url": url,
            "titulo": title,
            "fecha_publicacion": date,
            "descripcion": "",
            "categoria": None,
            "procedimiento": None,
            "adjuntos": [],
        })
    pages = []
    for a in soup.select("a[href]"):
        target = urljoin(page_url, a["href"])
        if urlparse(target).hostname != urlparse(SITE).hostname or urlparse(target).path != "/actualidad":
            continue
        query = parse_qs(urlparse(target).query)
        for value in query.get("page", []):
            if value.isdigit():
                pages.append(int(value))
    years = []
    for option in soup.select("select[name='anio[value][year]'] option"):
        if option.get("value", "").isdigit():
            years.append(int(option["value"]))
    return rows, sorted(set(pages)), sorted(set(years))


def _archive_page_url(year: int, page: int) -> str:
    params = {"anio[value][year]": str(year)}
    if page:
        params["page"] = str(page)
    return ACTUALIDAD + "?" + urlencode(params)


def _read_actualidad(fetch: Callable[[str], str]) -> tuple[list[dict], int, bool]:
    """Read every year offered by the official archive and each page in that year."""
    first_html = fetch(ACTUALIDAD)
    _, _, years = parse_actualidad(first_html, ACTUALIDAD)
    if not years:
        raise ValueError("El archivo de actualidad no expone años ni estructura conocida")
    records: dict[str, dict] = {}
    visited: set[str] = set()
    truncated = False
    for year in years:
        page = 0
        year_pages: set[int] = set()
        while True:
            url = _archive_page_url(year, page)
            if url in visited:
                truncated = True
                break
            visited.add(url)
            try:
                body = first_html if year == years[-1] and page == 0 else fetch(url)
            except Exception:
                truncated = True
                break
            rows, available_pages, _ = parse_actualidad(body, url)
            for row in rows:
                records.setdefault(row["id"], row)
            if page in year_pages:
                truncated = True
                break
            year_pages.add(page)
            # Drupal pager links expose the page numbers still available. Follow
            # the next sequential page until it is no longer linked.
            if page + 1 in available_pages:
                page += 1
                continue
            break
    return list(records.values()), len(visited), truncated


def parse_planning_page(html: str, page_url: str = PLANNING) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for a in soup.select("a[href]"):
        if a.get_text(" ", strip=True).casefold() != "normas urbanisticas municipales":
            continue
        url = urljoin(page_url, a["href"])
        if urlparse(url).hostname not in {"servicios.jcyl.es", "www.duruelodelasierra.es"}:
            continue
        parsed = urlparse(url)
        if parsed.hostname == "servicios.jcyl.es":
            path = parsed.path.split(";", 1)[0]
            url = f"https://servicios.jcyl.es{path}?{parsed.query}" if parsed.query else f"https://servicios.jcyl.es{path}"
        key = _stable_id("proyecto", url)
        rows.append({"id": key, "municipio": "Duruelo de la Sierra", "codigo_ine": "42078",
                     "titulo": "Normas Urbanísticas Municipales", "tipo": "planeamiento_urbanistico",
                     "url": url, "inventory_url": page_url, "source": "ayuntamiento_y_archivo_jcyl",
                     "origen": "normas_urbanisticas_municipales", "publication_ready": False,
                     "geometry_status": "unavailable"})
    if not rows:
        raise ValueError("La página oficial ya no expone el documento de Normas Urbanísticas Municipales")
    return list({row["id"]: row for row in rows}.values())


class DurueloDeLaSierraAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": UA})

    def _get(self, url: str) -> str:
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(url).hostname:
            raise ValueError(f"Redirect fuera del host oficial: {response.url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: dict[str, dict] = {}
        truncated = False
        clicks = 0
        try:
            board = read_board(board_url)
            clicks += board.clicks
            for row in board.anuncios:
                rows[row["id"]] = {**row, "fuentes": ["gestiona"]}
        except Exception:
            truncated = True
        try:
            website_rows, pages, website_truncated = _read_actualidad(self._get)
            clicks += pages
            truncated = truncated or website_truncated
            for row in website_rows:
                existing = next((candidate for candidate in rows.values()
                                 if "gestiona" in candidate.get("fuentes", [])
                                 and candidate.get("titulo", "").strip().casefold() == row["titulo"].strip().casefold()
                                 and candidate.get("fecha_publicacion") == row.get("fecha_publicacion")), None)
                if existing:
                    existing["fuentes"] = ["gestiona", "web_municipal_actualidad"]
                    existing["url_municipal"] = row["url"]
                    existing["adjuntos"] = row.get("adjuntos", [])
                else:
                    rows.setdefault(row["id"], row)
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        rows = parse_planning_page(self._get(PLANNING))
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
