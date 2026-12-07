"""Public municipal notice sources for Puebla de Alcocer.

The official site embeds its Bandomovil "Bandos y Edictos" archive, publishes
a municipal BOP list, and links to a Gestiona electronic notice board.  All
three are read without subject or date filters.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


OFFICIAL_HOME = "https://puebladealcocer.es/"
BOP_URL = "https://puebladealcocer.es/bop.php"
BANDOMOVIL_URL = "https://www.bandomovil.com/web_widget.php?municipio=puebladealcocer"
GESTIONA_BOARD_URL = "https://puebladealcocer.sedelectronica.es/board/"
SITEX_PAGE = "https://sitex.juntaex.es/SITEX/planeamiento"
SITEX_LIST_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/listadoresultadossigcat"
SITEX_MUNICIPALITY_ID = "147"
USER_AGENT = "homes-municipio-puebla-de-alcocer/1.0"
_DATE = re.compile(r"\b(\d{1,2})[-/]([A-Za-zÁÉÍÓÚáéíóúñÑ]+|\d{1,2})[-/](\d{2,4})(?:\s+(\d{1,2}):(\d{2}))?\b")
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _iso_date(raw: str | None) -> str | None:
    match = _DATE.search(raw or "")
    if not match:
        return None
    day, month, year = match.group(1, 2, 3)
    try:
        month_num = int(month) if month.isdigit() else _MONTHS[month.lower()]
        year_num = int(year)
        if year_num < 100:
            year_num += 2000
        return date(year_num, month_num, int(day)).isoformat()
    except (ValueError, KeyError):
        return None


def _stable_id(source: str, identity: str) -> str:
    return f"puebla-alcocer-{source}-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]


def parse_bandomovil_page(page_html: str, page_url: str) -> list[dict]:
    """Parse all notice cards from one official embedded Bandomovil archive page."""
    soup = BeautifulSoup(page_html, "html.parser")
    records: dict[str, dict] = {}
    for link in soup.select('a[href*="sec=Bando"][href*="id="]'):
        target = urljoin(page_url, link.get("href", ""))
        query = parse_qs(urlparse(target).query)
        notice_id = (query.get("id") or [None])[0]
        if not notice_id:
            continue
        title = link.get("title", "").strip()
        if not title:
            title_node = link.select_one("h1, h2, h3, h4, h5, h6")
            title = title_node.get_text(" ", strip=True) if title_node else ""
        title = title or link.get_text(" ", strip=True)
        if not title:
            continue
        card = link
        date_text = category = description = ""
        paragraphs = card.select("p")
        for paragraph in paragraphs:
            value = paragraph.get_text(" ", strip=True)
            if not date_text and _iso_date(value):
                date_text = value
            elif value and not description:
                description = value
        spans = [node.get_text(" ", strip=True) for node in card.select("span")]
        for value in spans:
            if not category and value and not _iso_date(value):
                category = value
        row = {
            "id": _stable_id("bandomovil", notice_id),
            "fuente_original": "Bandomovil (tablón municipal embebido)",
            "url": target,
            "titulo": title,
            "fecha_publicacion": _iso_date(date_text),
            "categoria": category or None,
            "descripcion": description or None,
            "procedimiento": None,
            "adjuntos": [],
        }
        records.setdefault(row["id"], row)
    return list(records.values())


def parse_bop_page(page_html: str, page_url: str = BOP_URL) -> list[dict]:
    """Parse the BOP notices that the municipal website exposes on its own page."""
    soup = BeautifulSoup(page_html, "html.parser")
    records: dict[str, dict] = {}
    for link in soup.select('a[href*="/bop/ventana_anuncio.php"]'):
        target = urljoin(page_url, link.get("href", ""))
        query = parse_qs(urlparse(target).query)
        announcement_id = (query.get("id_anuncio") or [None])[0]
        title = link.get("title", "").strip() or link.get_text(" ", strip=True)
        if not announcement_id or not title:
            continue
        container = link.find_parent("li")
        date_text = container.get_text(" ", strip=True) if container else ""
        identity = announcement_id
        row = {
            "id": _stable_id("bop-badajoz", identity),
            "fuente_original": "BOP de Badajoz (lista municipal)",
            "url": target,
            "titulo": title,
            "fecha_publicacion": _iso_date(date_text),
            "expediente": re.search(r"\[(\d+/\d{4})\]", title).group(1) if re.search(r"\[(\d+/\d{4})\]", title) else None,
            "categoria": "Boletín Oficial de la Provincia",
            "descripcion": None,
            "procedimiento": None,
            "adjuntos": [],
        }
        records.setdefault(row["id"], row)
    return list(records.values())


def parse_sitex_inventory(page_html: str, base_url: str = "https://sitex.juntaex.es") -> list[dict]:
    """Parse the municipality-specific SITEX AJAX result without date filtering."""
    soup = BeautifulSoup(page_html, "html.parser")
    records: dict[str, dict] = {}
    for item in soup.select('li[id^="enlaceexpediente"]'):
        link = item.select_one('a[onclick*="/ptofiguras/viewsigcat/"]')
        if link is None:
            continue
        match = re.search(r"viewsigcat/(\d+)", link.get("onclick", ""))
        if not match:
            continue
        figure_id = match.group(1)
        title = link.get("title", "").strip()
        if not title:
            title = link.get_text(" ", strip=True)
        if not title:
            continue
        state_img = item.select_one("img[title], img[alt]")
        state = (state_img.get("title") or state_img.get("alt")) if state_img else None
        published = re.search(r"fecha publicación A\.D\.\s*:\s*(\d{2}/\d{2}/\d{4})", title, re.I)
        canonical_title = re.sub(r"\s*-\s*\(fecha publicación A\.D\..*?\)\s*$", "", title, flags=re.I).strip()
        detail_url = urljoin(base_url, f"/SITEX/ptofiguras/viewsigcat/{figure_id}")
        records.setdefault(figure_id, {
            "id": f"puebla-de-alcocer-sitex-{figure_id}",
            "municipio": "Puebla de Alcocer",
            "codigo_ine": "06102",
            "titulo": canonical_title,
            "tipo": "planeamiento_urbanistico",
            "estado_planeamiento": state,
            "fecha_publicacion": _iso_date(published.group(1)) if published else None,
            "url": detail_url,
            "source": "Junta de Extremadura - SITEX",
            "origen": "registro_planeamiento_municipal",
            "publication_ready": False,
            "geometry_status": "unavailable",
            "documentos": [],
        })
    return list(records.values())


def parse_sitex_documents(page_html: str, detail_url: str) -> list[dict]:
    """Return public planning publication links shown on a SITEX instrument page."""
    soup = BeautifulSoup(page_html, "html.parser")
    documents: dict[str, dict] = {}
    for link in soup.select("a[href]"):
        href = urljoin(detail_url, link.get("href", ""))
        parsed = urlparse(href)
        path = parsed.path.lower()
        if parsed.scheme not in {"http", "https"}:
            continue
        if not (path.endswith((".pdf", ".doc", ".docx", ".zip")) or "/documentos/" in path):
            continue
        if "/files/calificacion/" in path:
            continue
        title = link.get_text(" ", strip=True)
        documents.setdefault(href, {"titulo": title or None, "url": href})
    return list(documents.values())


def enrich_bop_notice(record: dict, page_html: str) -> dict:
    """Add the full text and public attachment links from a linked BOP notice."""
    soup = BeautifulSoup(page_html, "html.parser")
    article = soup.select_one("article.bloque_anuncio")
    if article:
        record["descripcion"] = article.get_text(" ", strip=True)
    attachments: dict[str, dict] = {}
    for link in soup.select("article.bloque_anuncio a[href]"):
        href = urljoin(record["url"], link.get("href", ""))
        parsed = urlparse(href)
        if parsed.scheme in {"http", "https"} and parsed.hostname and parsed.hostname.endswith("dip-badajoz.es"):
            attachments.setdefault(href, {"titulo": link.get_text(" ", strip=True) or None, "url": href})
    record["adjuntos"] = list(attachments.values())
    return record


def _page_numbers(page_html: str, page_url: str) -> set[int]:
    soup = BeautifulSoup(page_html, "html.parser")
    pages = {1}
    for link in soup.select('a[href*="municipio=puebladealcocer"][href*="pag="]'):
        values = parse_qs(urlparse(urljoin(page_url, link.get("href", ""))).query).get("pag", [])
        if values and values[0].isdigit():
            pages.add(int(values[0]))
    return pages


def _fetch(url: str) -> str:
    response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    return response.text


def _retry_fetch(fetch, url: str, attempts: int = 3) -> str:
    last_error = None
    for attempt in range(attempts):
        try:
            return fetch(url)
        except Exception as exc:
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(0.25 * (attempt + 1))
    raise last_error


def _detail_metadata(record: dict, body: str) -> dict:
    """Expand a Bandomovil entry and retain publicly linked media/documents."""
    soup = BeautifulSoup(body, "html.parser")
    heading = soup.select_one("h1")
    if heading and heading.get_text(" ", strip=True):
        record["titulo"] = heading.get_text(" ", strip=True)
    category = soup.select_one("h3")
    if category and category.get_text(" ", strip=True):
        record["categoria"] = category.get_text(" ", strip=True)
    text = soup.get_text(" ", strip=True)
    if not record.get("fecha_publicacion"):
        record["fecha_publicacion"] = _iso_date(text)
    grid = soup.select_one(".grid")
    if grid:
        paragraphs = [p.get_text(" ", strip=True) for p in grid.select("p")]
        description = " ".join(p for p in paragraphs if p and not _iso_date(p))
        if description:
            record["descripcion"] = description
    attachments: dict[str, dict] = {}
    for link in soup.select("a[href]"):
        href = urljoin(record["url"], link.get("href", ""))
        parsed = urlparse(href)
        path = parsed.path.lower()
        if parsed.hostname not in {"www.bandomovil.com", "bandomovil.com"}:
            continue
        if "/userfiles/" not in path:
            continue
        attachments.setdefault(href, {"titulo": link.get_text(" ", strip=True) or None, "url": href})
    for image in soup.select("img[src]"):
        href = urljoin(record["url"], image.get("src", ""))
        parsed = urlparse(href)
        if parsed.hostname in {"www.bandomovil.com", "bandomovil.com"} and "/userfiles/" in parsed.path.lower():
            attachments.setdefault(href, {"titulo": image.get("alt") or None, "url": href})
    record["adjuntos"] = list(attachments.values())
    return record


class PueblaDeAlcocerAdapter(AyuntamientoAdapter):
    """Reader for the municipal notice board and its official mirrors."""

    slug = "puebla-de-alcocer"
    base_url = OFFICIAL_HOME
    MAX_ARCHIVE_PAGES = 100

    @classmethod
    def _read_bandomovil(cls, fetch=_fetch, *, expand_details: bool = True) -> tuple[list[dict], int, bool]:
        first_html = _retry_fetch(fetch, BANDOMOVIL_URL)
        discovered = _page_numbers(first_html, BANDOMOVIL_URL)
        last_page = max(discovered)
        truncated = last_page >= cls.MAX_ARCHIVE_PAGES
        if truncated:
            last_page = cls.MAX_ARCHIVE_PAGES
        rows: dict[str, dict] = {}
        pages_visited = 0
        for page_number in range(1, last_page + 1):
            page_url = BANDOMOVIL_URL if page_number == 1 else f"{BANDOMOVIL_URL}&pag={page_number}"
            try:
                body = first_html if page_number == 1 else _retry_fetch(fetch, page_url)
            except Exception:
                truncated = True
                continue
            pages_visited += 1
            for record in parse_bandomovil_page(body, page_url):
                rows.setdefault(record["id"], record)
            if page_number == 1:
                # The archive exposes its final numeric page even when it is omitted
                # from the compact pager controls on later pages.
                nums = _page_numbers(body, page_url)
                if nums:
                    last_page = min(max(nums), cls.MAX_ARCHIVE_PAGES)
        records = list(rows.values())
        if expand_details and records:
            detail_failures = False
            # Details expose attached source images/documents and longer descriptions.
            # A bounded pool keeps the archive sweep brisk without creating bursts.
            def expand(record):
                return record["id"], _detail_metadata(record.copy(), _retry_fetch(fetch, record["url"]))

            with ThreadPoolExecutor(max_workers=6) as pool:
                futures = [pool.submit(expand, record) for record in records]
                expanded: dict[str, dict] = {}
                for future in as_completed(futures):
                    try:
                        key, record = future.result()
                        expanded[key] = record
                    except Exception:
                        detail_failures = True
            records = [expanded.get(record["id"], record) for record in records]
            truncated |= detail_failures
        return records, pages_visited, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Return the deduplicated union of Gestiona, Bandomovil, and municipal BOP."""
        rows: dict[str, dict] = {}
        failures = False
        pages = 0
        try:
            gestiona = read_board(board_url)
            for record in gestiona.anuncios:
                record = {**record, "fuente_original": "Sede electrónica Gestiona"}
                rows.setdefault(record["id"], record)
            failures |= gestiona.truncated
        except Exception:
            # Other official mirrors remain useful; a failed source makes the union partial.
            failures = True

        try:
            bando_rows, pages, bando_truncated = self._read_bandomovil()
            for record in bando_rows:
                rows.setdefault(record["id"], record)
            failures |= bando_truncated
        except Exception:
            failures = True

        try:
            bop_html = _fetch(BOP_URL)
            for record in parse_bop_page(bop_html, BOP_URL):
                try:
                    record = enrich_bop_notice(record, _retry_fetch(_fetch, record["url"]))
                except Exception:
                    failures = True
                rows.setdefault(record["id"], record)
        except Exception:
            failures = True

        return BoardResult(
            board_url=board_url,
            anuncios=list(rows.values()),
            clicks=max(0, pages - 1),
            truncated=failures,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        session = requests.Session()
        headers = {"User-Agent": USER_AGENT}
        page = session.get(SITEX_PAGE, timeout=30, headers=headers)
        page.raise_for_status()
        listing = session.post(
            SITEX_LIST_URL,
            data={"municipioseleccionado": SITEX_MUNICIPALITY_ID},
            headers={**headers, "X-Update": "planeamientosindex", "Referer": SITEX_PAGE},
            timeout=30,
        )
        listing.raise_for_status()
        rows = parse_sitex_inventory(listing.text)
        if not rows:
            raise ValueError("SITEX devolvió un listado municipal vacío o no reconocido")
        for row in rows:
            detail = session.get(row["url"], timeout=30, headers=headers)
            detail.raise_for_status()
            row["documentos"] = parse_sitex_documents(detail.text, row["url"])
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "sitex_municipal_planning_register"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    # No public licence register was verified.
    @staticmethod
    def _write_empty(path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
