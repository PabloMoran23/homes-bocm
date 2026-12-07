"""Reader for Alcolea de Cinca's official Sedipualba notice board."""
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

BASE = "https://alcoleadecinca.sedipualba.es"
BOARD = BASE + "/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
UA = "homes-municipio-alcolea-de-cinca/1.0 (public municipal notice capture)"
PAGE_FIELD = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
YEAR_FIELD = "ctl00$ctl00$cphM$cph$ddlAño"
AREA_FIELD = "ctl00$ctl00$cphM$cph$ddlArea"
EVENT_TARGET = "__EVENTTARGET"
_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def iso_date(value: str) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_listing(html: str, listing_url: str, *, archived: bool = False) -> list[dict]:
    """Parse one Sedipualba grid page, retaining every notice row."""
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for row in soup.select("table.gridview tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        cells = row.find_all("td", recursive=False)
        if not link or not cells:
            continue
        title = link.get_text(" ", strip=True)
        if not title and cells:
            title = cells[-1].get_text(" ", strip=True)
        if not title:
            image = link.select_one("img[alt]")
            title = image.get("alt", "").strip() if image else ""
        href = urljoin(listing_url, link["href"])
        if urlparse(href).hostname != urlparse(BASE).hostname:
            continue
        ad_id_match = re.search(r"[?&]id=(\d+)", href)
        if not ad_id_match or not title:
            continue
        date_cell = next((cell for cell in cells if _DATE.search(cell.get_text(" ", strip=True))), cells[0])
        dates = _DATE.findall(date_cell.get_text(" ", strip=True))
        values = [iso_date("/".join(d)) for d in dates]
        published = values[0] if values else None
        end = values[1] if len(values) > 1 else None
        ad_id = ad_id_match.group(1)
        stable = "alcolea-sedipualba-" + hashlib.sha256(f"{urlparse(BASE).netloc}|{ad_id}".encode()).hexdigest()[:24]
        out.append({
            "id": stable,
            "fuente": "sedipualba",
            "sede": urlparse(BASE).netloc,
            "documento_id": ad_id,
            "titulo": title,
            "url": href,
            "source_url": listing_url,
            "fecha_publicacion": published,
            "fecha_fin": end,
            "categoria": cells[-2].get_text(" ", strip=True) or None if len(cells) > 3 else None,
            "archivado": archived,
        })
    return out


def _hidden_fields(soup: BeautifulSoup) -> dict[str, str]:
    return {str(node.get("name")): str(node.get("value") or "")
            for node in soup.select('form input[type="hidden"][name]')}


def _page_count(soup: BeautifulSoup) -> int:
    select = soup.find("select", attrs={"name": PAGE_FIELD})
    if not select:
        return 1
    return max(1, len(select.select("option")))


def _post_selection(session: requests.Session, url: str, html: str,
                    *, field: str, value: str, source_url: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    data = _hidden_fields(soup)
    data.update({EVENT_TARGET: field, "__EVENTARGUMENT": "", field: value})
    response = session.post(url, data=data, timeout=45, headers={"Referer": source_url})
    response.raise_for_status()
    if urlparse(response.url).hostname != urlparse(BASE).hostname:
        raise ValueError("unexpected redirect off Alcolea de Cinca's official sede")
    return response.text


def _search_year(session: requests.Session, html: str, year: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    data = _hidden_fields(soup)
    data.update({YEAR_FIELD: year, "ctl00$ctl00$cphM$cph$btnBuscar": "Buscar"})
    response = session.post(ARCHIVE, data=data, timeout=45, headers={"Referer": ARCHIVE})
    response.raise_for_status()
    if urlparse(response.url).hostname != urlparse(BASE).hostname:
        raise ValueError("unexpected redirect off Alcolea de Cinca's official sede")
    return response.text


def _detail(session: requests.Session, row: dict) -> dict:
    response = session.get(row["url"], timeout=45)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    text = soup.get_text(" ", strip=True)
    # Sedipualba labels the detail page's exposed-from date and publication ID.
    exposed = re.search(r"Expuesto actualmente desde el día\s*(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if exposed:
        row["fecha_publicacion"] = iso_date(exposed.group(1))
    docs = []
    for link in soup.select('a[href*="/tablondeanuncios/documento.aspx"]'):
        target = urljoin(row["url"], link["href"])
        if urlparse(target).hostname != urlparse(BASE).hostname:
            continue
        label = link.get_text(" ", strip=True)
        wrapper = link.find_parent(class_="adjunto")
        doc_title = wrapper.select_one(".adjunto-titulo") if wrapper else None
        docs.append({"titulo": (doc_title.get_text(" ", strip=True) if doc_title else label) or None, "url": target})
    if docs:
        row["adjuntos"] = docs
    # Retain exact visible details without attempting to infer a type or category.
    description = re.search(r"(?:Descripción|Observaciones)\s*:?\s*(.{1,600}?)(?:Documentos del anuncio|Código de anuncio|Ayuntamiento de Alcolea)", text, re.I)
    if description:
        row["descripcion"] = description.group(1).strip()
    return row


class AlcoleaDeCincaAyuntamientoAdapter(AyuntamientoAdapter):
    """Public Sedipualba municipal board and retired-notice archive reader."""

    def __init__(self, slug: str = "alcolea-de-cinca", config=None, base_url: str = BASE):
        super().__init__(slug, config, base_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != urlparse(BASE).hostname:
            raise ValueError("board_url must use Alcolea de Cinca's official Sedipualba host")
        session = requests.Session()
        session.headers.update({"User-Agent": UA})
        first = session.get(board_url, timeout=45)
        first.raise_for_status()
        if urlparse(first.url).hostname != urlparse(BASE).hostname:
            raise ValueError("unexpected redirect off Alcolea de Cinca's official sede")
        seen: dict[str, dict] = {}
        for item in parse_listing(first.text, first.url):
            seen[item["id"]] = item

        clicks = 0
        truncated = False
        # The retired notices archive exposes all years (2011 onward) and its
        # page selector. Query each offered year and every page in that year.
        try:
            archive = session.get(ARCHIVE, timeout=45)
            archive.raise_for_status()
            archive_soup = BeautifulSoup(archive.text, "html.parser")
            year_select = archive_soup.find("select", attrs={"name": YEAR_FIELD})
            if year_select is None:
                raise ValueError("archive year selector is missing")
            years = [o.get("value", "") for o in year_select.select("option") if re.fullmatch(r"\d{4}", o.get("value", ""))]
            # Start at the all-years view; selecting a year uses the same
            # public ASP.NET postback and retains the session/viewstate.
            current = archive.text
            for year in years:
                year_html = _search_year(session, current, year)
                current = year_html
                pages = _page_count(BeautifulSoup(year_html, "html.parser"))
                current = year_html
                for page_index in range(pages):
                    if page_index:
                        current = _post_selection(session, ARCHIVE, current, field=PAGE_FIELD, value=str(page_index), source_url=ARCHIVE)
                    clicks += 1
                    for item in parse_listing(current, ARCHIVE, archived=True):
                        seen.setdefault(item["id"], item)
        except Exception:
            truncated = True

        # Resolve details and attachment links for every distinct captured notice.
        # A failed detail is a coverage gap, but does not discard list metadata.
        enriched = []
        for item in seen.values():
            try:
                enriched.append(_detail(session, item))
            except Exception:
                truncated = True
                enriched.append(item)
        return BoardResult(board_url=board_url, anuncios=enriched, clicks=clicks, truncated=truncated)

    @staticmethod
    def _empty(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)
