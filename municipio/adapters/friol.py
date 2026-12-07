"""Friol official notice boards and planning document inventory."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://friol.sedelectronica.gal/board/"
HOME_URL = "https://friol.sedelectronica.gal/info.0"
LEGACY_BOARD_URL = "https://www.concellodefriol.es/seccion/1/6/Tablon-Municipal.html"
PXOM_URL = "https://www.concellodefriol.es/pxom/archivos/"
USER_AGENT = "homes-municipio-friol/1.0"
MAX_PAGES = 30


def _clean(value: str) -> str:
    return " ".join(value.split())


def _confirms_empty(body: str) -> bool:
    text = " ".join(body.lower().split())
    return any(marker in text for marker in (
        "no hay anuncios", "non hai anuncios", "non hai ningún anuncio",
        "non hai ningun anuncio", "no se encontraron resultados", "0 anuncios",
    ))


def _iso_date(value: str | None) -> str | None:
    text = value or ""
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if match:
        parts = (int(match[3]), int(match[2]), int(match[1]))
    else:
        match = re.search(r"(\d{1,2})\s+([A-Za-záéíóúñ]+)\s+(?:de\s+)?(\d{4})", text, re.I)
        if not match:
            return None
        month_name = unicodedata.normalize("NFD", match[2].lower()).encode("ascii", "ignore").decode()
        months = {
            "xaneiro": 1, "febreiro": 2, "marzo": 3, "abril": 4, "maio": 5,
            "xuño": 6, "xuno": 6, "xullo": 7, "agosto": 8, "setembro": 9,
            "outubro": 10, "novembro": 11, "decembro": 12,
        }
        # Accent stripping maps xuño to xuno.
        month = months.get(month_name)
        if not month:
            return None
        parts = (int(match[3]), month, int(match[1]))
    try:
        return date(*parts).isoformat()
    except ValueError:
        return None


class _BoardHTML(HTMLParser):
    """Extract announcement rows and next-page links from official HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_row = False
        self.in_cell = False
        self.cell_class = ""
        self.cell_parts: list[str] = []
        self.cells: dict[str, str] = {}
        self.row_links: list[tuple[str, str]] = []
        self.active_link: tuple[str, str] | None = None
        self.active_link_parts: list[str] = []
        self.any_link: tuple[str, str] | None = None
        self.any_link_parts: list[str] = []
        self.rows: list[dict[str, Any]] = []
        self.archive_links: list[tuple[str, str]] = []
        self.next_links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_d = dict(attrs)
        classes = (attrs_d.get("class") or "").split()
        if tag == "tr":
            self.in_row, self.cells, self.row_links = True, {}, []
        elif tag in {"td", "th"} and self.in_row:
            self.in_cell = True
            self.cell_class = next((c for c in classes if c.startswith("class_")), "")
            self.cell_parts = []
        elif tag == "a":
            href = attrs_d.get("href") or ""
            rel = (attrs_d.get("rel") or "").lower().split()
            label = (attrs_d.get("aria-label") or "").lower()
            title = (attrs_d.get("title") or "").lower()
            if "next" in rel or any(word in f"{label} {title}" for word in ("next", "seguinte", "siguiente")):
                self.next_links.append(href)
            self.any_link = (href, "")
            self.any_link_parts = []
            self.active_link = (href, attrs_d.get("title") or "") if self.in_row else None
            self.active_link_parts = []

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            self.cell_parts.append(data)
        if self.active_link is not None:
            self.active_link_parts.append(data)
        if self.any_link is not None:
            self.any_link_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.active_link is not None:
            href, title = self.active_link
            label = _clean(" ".join(self.active_link_parts))
            if href:
                self.row_links.append((href, title or label))
            self.active_link = None
            self.active_link_parts = []
        if tag == "a" and self.any_link is not None:
            href, _ = self.any_link
            label = _clean(" ".join(self.any_link_parts))
            if label.lower() in {"seguinte", "siguiente", "next", "continuar"} and href:
                self.next_links.append(href)
            self.any_link = None
            self.any_link_parts = []
        elif tag in {"td", "th"} and self.in_cell:
            if self.cell_class:
                self.cells[self.cell_class] = _clean(" ".join(self.cell_parts))
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            title = self.cells.get("class_name") or (self.row_links[0][1] if self.row_links else "")
            if title:
                self.rows.append({"cells": dict(self.cells), "links": list(self.row_links)})
            self.in_row = False


def parse_board_page(body: str, page_url: str, source: str = "friol-sede") -> tuple[list[dict[str, Any]], list[str]]:
    parsed = _BoardHTML()
    parsed.feed(body)
    records: list[dict[str, Any]] = []
    for row in parsed.rows:
        cells = row["cells"]
        title = cells.get("class_name") or row["links"][0][1]
        href = next((h for h, _ in row["links"] if "preview-document/" in h), "")
        if not href and row["links"]:
            href = row["links"][0][0]
        document_url = urljoin(page_url, href) if href else page_url
        document_id_match = re.search(r"/preview-document/([^/?#]+)", document_url)
        identity = document_id_match.group(1) if document_id_match else document_url
        rec: dict[str, Any] = {
            "id": f"friol-{source}-" + hashlib.sha256(f"{source}|{identity}".encode()).hexdigest()[:24],
            "fuente": source,
            "sede": urlparse(page_url).netloc,
            "documento_id": document_id_match.group(1) if document_id_match else None,
            "url": document_url,
            "url_tablero": page_url,
            "titulo": title,
        }
        mapping = {
            "class_folderCode": "expediente",
            "class_folderName": "procedimiento",
            "class_boardCategory": "categoria",
            "class_description": "descripcion",
        }
        for css, key in mapping.items():
            if cells.get(css):
                rec[key] = cells[css]
        published = _iso_date(cells.get("class_dateFrom") or cells.get("class_startDate") or cells.get("class_date"))
        if published:
            rec["fecha_publicacion"] = published
        # Keep the source's remaining visible cells without inferring their meaning.
        rec["celdas"] = {key: value for key, value in cells.items() if key not in mapping and key != "class_name"}
        records.append(rec)
    # The legacy site uses root-relative paths without a leading slash.
    origin = f"{urlparse(page_url).scheme}://{urlparse(page_url).netloc}/"
    next_urls = [
        urljoin(origin if href.startswith("seccion/") else page_url, href)
        for href in parsed.next_links if href
    ]
    soup = BeautifulSoup(body, "html.parser")
    for anchor in soup.select('a[href]'):
        href = anchor.get("href", "")
        if "ampliar/" not in href:
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        container = anchor.find_parent("div", class_="col-xs-12")
        raw_date = container.find("span").get_text(" ", strip=True) if container and container.find("span") else ""
        document_url = urljoin(origin, href)
        identity = document_url
        record: dict[str, Any] = {
            "id": "friol-archivo-" + hashlib.sha256(f"friol-archivo|{identity}".encode()).hexdigest()[:24],
            "fuente": "friol-archivo", "sede": urlparse(page_url).netloc,
            "documento_id": None, "url": document_url, "url_tablero": page_url,
            "titulo": title,
        }
        published = _iso_date(raw_date)
        if published:
            record["fecha_publicacion"] = published
        records.append(record)
    return records, next_urls


def read_html_pages(start_url: str, fetch: Callable[[str], str], *, max_pages: int = MAX_PAGES, source: str = "friol-legacy") -> tuple[list[dict[str, Any]], int, bool]:
    """Follow exposed next-page links; a failed page, loop, or cap is incomplete."""
    visited: set[str] = set()
    records: dict[str, dict[str, Any]] = {}
    current = start_url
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
            body = fetch(current)
        except Exception:
            truncated = True
            break
        pages += 1
        rows, next_urls = parse_board_page(body, current, source)
        if not rows and not _confirms_empty(body):
            truncated = True
            break
        for row in rows:
            records.setdefault(row["id"], row)
        next_url = next((url for url in next_urls if url not in visited), None)
        if next_urls and next_url is None:
            if not all(url == current for url in next_urls):
                truncated = True
            current = ""
        else:
            current = next_url or ""
    return list(records.values()), pages, truncated


def _fetch_html(url: str) -> str:
    response = requests.get(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"}, timeout=30)
    response.raise_for_status()
    if len(response.content) > 4_000_000:
        raise ValueError(f"Oversized HTML response at {url}")
    return response.text


def _enrich_legacy_detail(row: dict[str, Any], body: str) -> None:
    """Retain source description and document links exposed by each old-board item."""
    soup = BeautifulSoup(body, "html.parser")
    main = soup.select_one("div.col-xs-12.col-sm-9")
    if not main:
        return
    title = row.get("titulo", "")
    detail_block = None
    paragraphs = []
    for paragraph in main.find_all("p"):
        text = _clean(paragraph.get_text(" ", strip=True))
        if text and text != title:
            paragraphs.append(text)
            if detail_block is None:
                detail_block = paragraph.find_parent("div", class_="col-xs-12") or paragraph.parent
    if paragraphs:
        row["descripcion"] = "\n".join(dict.fromkeys(paragraphs))
    attachments: list[str] = []
    content = detail_block or main
    for anchor in content.select("a[href]"):
        href = urljoin(row["url"], anchor.get("href", ""))
        if not href or urlparse(href).scheme not in {"http", "https"}:
            continue
        path = urlparse(href).path.lower()
        is_document = path.endswith((".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".zip")) or "/userfiles/" in path
        is_external = urlparse(href).netloc != urlparse(row["url"]).netloc
        if not (is_document or is_external):
            continue
        if href not in attachments:
            attachments.append(href)
    if attachments:
        row["adjuntos"] = attachments


class FriolAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        # The current ePublico board is Gestiona; use its shared session-aware reader.
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})

        def fetch(request: Any) -> str:
            response = session.get(request.full_url, headers=dict(request.header_items()), timeout=45)
            response.raise_for_status()
            return response.text

        active = read_board(board_url, fetch=fetch)
        if not active.anuncios:
            try:
                empty_page = session.get(board_url, timeout=45)
                empty_page.raise_for_status()
                if not _confirms_empty(empty_page.text):
                    active.truncated = True
            except Exception:
                active.truncated = True
        rows_by_id = {row["id"]: row for row in active.anuncios}
        # The council site exposes a second, older municipal archive. Follow its
        # live next links until the terminal page (which links to itself).
        legacy_rows, legacy_pages, legacy_truncated = read_html_pages(
            LEGACY_BOARD_URL, _fetch_html, source="friol-archivo"
        )
        detail_pages = 0
        detail_truncated = False
        for row in legacy_rows:
            try:
                _enrich_legacy_detail(row, _fetch_html(row["url"]))
                detail_pages += 1
            except Exception:
                detail_truncated = True
        for row in legacy_rows:
            rows_by_id.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(rows_by_id.values()),
            clicks=active.clicks + max(0, legacy_pages - 1) + detail_pages,
            truncated=active.truncated or legacy_truncated or detail_truncated,
        )

    def _planning_records(self) -> list[dict[str, Any]]:
        response = requests.get(PXOM_URL, headers={"User-Agent": USER_AGENT}, timeout=30)
        response.raise_for_status()
        if len(response.content) > 2_000_000:
            raise ValueError("Friol PXOM archive exceeds bounded response size")
        page = response.text
        if "01 Memoria" not in page or "07 Normas Urbanisticas" not in page:
            raise ValueError("Friol PXOM archive no longer exposes its verified document groups")
        return [{
            "id": "friol-proy-" + hashlib.sha256(PXOM_URL.encode()).hexdigest()[:16],
            "municipio": "Friol", "codigo_ine": "27020",
            "titulo": "Plan Xeral de Ordenación Municipal de Friol (PXOM)",
            "tipo": "PXOM", "fase": "aprobación inicial",
            "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
            "url": "https://www.concellodefriol.es/seccion/26/81/Plan-Xeral-de-Ordenacion-Municipal--PXOM-.html",
            "url_documento": PXOM_URL,
            "source": "ayuntamiento", "origen": "inventario_planeamiento",
            "descripcion": "Arquivo municipal oficial con memoria, planos, normas urbanísticas, estratexia de actuación, estudo económico, catálogo e documentos ambientais. A documentación identificada describe o PXOM en fase de aprobación inicial; non se infire aprobación definitiva nin data de publicación.",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se verificó geometría enlazada a proyectos concretos",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning_records()
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "source": PXOM_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
