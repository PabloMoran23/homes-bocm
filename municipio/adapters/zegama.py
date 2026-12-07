"""Public notice capture for Zegama's municipal board and Gipuzkoa mirror."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


MUNICIPAL_BOARD = "https://www.zegama.eus/es/tabl%C3%B3n-de-anuncios"
GIPUZKOA_EXPOSURE_BOARD = "https://erakunde.egoitza.gipuzkoa.eus/?De=02515"
OPE_BOARD = "https://erakunde.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/025?idioma=es"
PLANNING_PAGE = "https://www.zegama.eus/eu/arau-subsidiarioak"
USER_AGENT = "homes-municipio-zegama/1.0"
DATE_RE = re.compile(r"^(\d{1,4})[·./-](\d{1,2})[·./-](\d{1,4})$")
EMPTY_PROVINCIAL = (
    "ez da espedienterik aurkitu",
    "no se han encontrado expedientes",
    "no se encontraron expedientes",
)


def _iso_date(value: str | None) -> str | None:
    match = DATE_RE.fullmatch((value or "").strip())
    if not match:
        return None
    first, month, last = (int(value) for value in match.groups())
    if len(match.group(1)) == 4:
        year, day = first, last
    else:
        day, year = first, last
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _source_id(source: str, identity: str) -> str:
    digest = hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:24]
    return f"zegama-{source}-{digest}"


def parse_municipal_page(page: str, page_url: str = MUNICIPAL_BOARD) -> list[dict[str, Any]]:
    """Parse all published rows from one official Zegama tablon page."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    for card in soup.select(".documentos .documento"):
        title_link = card.select_one(".titulo a[href]")
        if not title_link:
            continue
        title = title_link.get_text(" ", strip=True)
        if not title:
            continue
        source_url = urljoin(page_url, unescape(title_link["href"]))
        if urlparse(source_url).hostname != "www.zegama.eus":
            continue
        info = card.select_one(".datos")
        raw_date = info.select_one(".fecha").get_text(" ", strip=True) if info and info.select_one(".fecha") else None
        category = info.select_one(".categoria").get_text(" ", strip=True) if info and info.select_one(".categoria") else None
        description = info.select_one(".descripcion").get_text(" ", strip=True) if info and info.select_one(".descripcion") else None
        attachment_link = card.select_one(".tipo-peso a[href]")
        attachment_url = urljoin(page_url, unescape(attachment_link["href"])) if attachment_link else source_url
        records.append({
            "id": _source_id("municipal", source_url),
            "fuente": "zegama_tabla_anuncios",
            "fuente_listado": "tablón municipal www.zegama.eus",
            "sede": "www.zegama.eus",
            "documento_id": source_url.rstrip("/").rsplit("/", 1)[-1],
            "titulo": title,
            "url": source_url,
            "fecha_publicacion": _iso_date(raw_date),
            "fecha_fuente": raw_date,
            "categoria": category or None,
            "descripcion": description or None,
            "expediente": None,
            "procedimiento": None,
            "adjuntos": [{"titulo": "pdf", "url": attachment_url}] if attachment_link else [],
        })
    return records


def parse_gipuzkoa_page(page: str, page_url: str = GIPUZKOA_EXPOSURE_BOARD) -> list[dict[str, Any]]:
    """Parse the public-exposure board dedicated to Zegama on Gipuzkoa's e-office."""
    soup = BeautifulSoup(page, "html.parser")
    visible = " ".join(soup.stripped_strings).casefold()
    if any(message in visible for message in EMPTY_PROVINCIAL):
        return []
    records: list[dict[str, Any]] = []
    for row in soup.select("tr"):
        link = row.select_one("a[href]")
        if not link:
            continue
        title = link.get_text(" ", strip=True)
        href = urljoin(page_url, unescape(link["href"]))
        if not title or urlparse(href).hostname not in {"erakunde.egoitza.gipuzkoa.eus", "udal.egoitza.gipuzkoa.eus"}:
            continue
        cells = [cell.get_text(" ", strip=True) for cell in row.select("th, td")]
        date_value = next((_iso_date(cell) for cell in cells if _iso_date(cell)), None)
        record = {
            "id": _source_id("gipuzkoa", href),
            "fuente": "zegama_exposicion_publica_gipuzkoa",
            "fuente_listado": "Exposición pública de Zegama en la sede de Gipuzkoa",
            "sede": urlparse(href).hostname,
            "documento_id": href,
            "titulo": title,
            "url": href,
            "fecha_publicacion": date_value,
            "expediente": next((cell for cell in cells if re.search(r"\b\d{4}/\d+\b", cell)), None),
            "categoria": None,
            "descripcion": " | ".join(cells) or None,
            "procedimiento": None,
            "adjuntos": [],
        }
        records.append(record)
    if records:
        return records
    # This board currently renders an explicit empty-state sentence. A changed
    # page without either rows or that sentence is not evidence of completeness.
    if "jendaurreko erakustaldia" in visible or "exposición pública" in visible:
        raise ValueError("Gipuzkoa public-exposure page has no recognizable rows or confirmed empty state")
    raise ValueError("Gipuzkoa page is not the Zegama public-exposure board")


def parse_ope_page(page: str, page_url: str = OPE_BOARD) -> list[dict[str, Any]]:
    """Parse all employment processes from Gipuzkoa's Zegama-specific OPE list."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for link in soup.select('a[href*="/concursosAytos/"]'):
        href = urljoin(page_url, unescape(link["href"]))
        if not re.search(r"/concursosAytos/\d+/\d+/25/ver(?:\?|$)", href):
            continue
        if urlparse(href).hostname != "erakunde.egoitza.gipuzkoa.eus":
            continue
        title = link.get_text(" ", strip=True)
        if not title:
            continue
        records.setdefault(href, {
            "id": _source_id("ope", href),
            "fuente": "zegama_ope_gipuzkoa",
            "fuente_listado": "Ofertas de empleo público de Zegama en la sede de Gipuzkoa",
            "sede": "erakunde.egoitza.gipuzkoa.eus",
            "documento_id": href.rstrip("/").split("/")[-4],
            "titulo": title,
            "url": href,
            "fecha_publicacion": None,
            "categoria": "Ofertas de empleo público",
            "descripcion": None,
            "expediente": None,
            "procedimiento": title,
            "adjuntos": [],
        })
    if records:
        return list(records.values())
    visible = " ".join(soup.stripped_strings).casefold()
    if "ofertas de empleo" in visible or "enplegu publikoaren eskaintza" in visible:
        return []
    raise ValueError("Gipuzkoa OPE page has no recognizable Zegama list")


def parse_ope_detail(page: str, page_url: str, record: dict[str, Any]) -> dict[str, Any]:
    """Enrich an OPE listing entry with explicit dates and linked source documents."""
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    if "Expediente" not in text and "Espedientea" not in text:
        raise ValueError(f"OPE detail has no recognizable expediente: {page_url}")
    expediente_match = re.search(r"(?:Expediente|Espedientea)\s+([A-Z0-9/-]+)", text, re.I)
    if expediente_match:
        record["expediente"] = expediente_match.group(1)
    publication_match = re.search(r"Boletín Oficial de Gipuzkoa\s+(\d{2}/\d{2}/\d{4})", text, re.I)
    if not publication_match:
        publication_match = re.search(r"Gipuzkoako Aldizkari Ofiziala\s+(\d{2}/\d{2}/\d{4})", text, re.I)
    if publication_match:
        record["fecha_publicacion"] = _iso_date(publication_match.group(1).replace("/", "·"))
    period = re.search(r"Periodo de inscripción\s+(\d{2}/\d{2}/\d{4})\s*[-–]\s*(\d{2}/\d{2}/\d{4})", text, re.I)
    if period:
        record["fecha_inicio"] = _iso_date(period.group(1).replace("/", "·"))
        record["fecha_fin"] = _iso_date(period.group(2).replace("/", "·"))
    record["descripcion"] = text[:4000]
    attachments: dict[str, dict[str, str]] = {}
    for link in soup.select("a[href]"):
        href = urljoin(page_url, unescape(link["href"]))
        if href == page_url or "concursosAytos" in href and href.rstrip("/").endswith("/ver"):
            continue
        parsed = urlparse(href)
        label = link.get_text(" ", strip=True) or "Documento"
        is_document = (
            parsed.path.lower().endswith((".pdf", ".doc", ".docx", ".odt"))
            or "/convocatorias/seleccion/" in parsed.path
            or "/gao-bog/" in parsed.path
        )
        if is_document:
            attachments.setdefault(href, {"titulo": label, "url": href})
    record["adjuntos"] = list(attachments.values())
    return record


def parse_planning_page(page: str, page_url: str = PLANNING_PAGE) -> list[dict[str, Any]]:
    """Parse the town's published planning instruments and their source PDFs."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for card in soup.select(".documentos .documento"):
        info = card.select_one(".datos")
        title_link = info.select_one(".titulo a[href]") if info else None
        if not title_link:
            continue
        title = title_link.get_text(" ", strip=True)
        document_url = urljoin(page_url, unescape(title_link["href"]))
        if urlparse(document_url).hostname != "www.zegama.eus":
            continue
        date_text = info.select_one(".fecha").get_text(" ", strip=True) if info.select_one(".fecha") else None
        category = info.select_one(".categoria").get_text(" ", strip=True) if info.select_one(".categoria") else None
        attachment = card.select_one(".tipo-peso a[href]")
        attachment_url = urljoin(page_url, unescape(attachment["href"])) if attachment else document_url
        rows.append({
            "id": _source_id("proyecto", document_url),
            "municipio": "Zegama",
            "codigo_ine": "20025",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "instrumento": title,
            "fecha": None,
            "fecha_publicacion": _iso_date(date_text),
            "fecha_fuente": date_text,
            "url": page_url,
            "url_documento": document_url,
            "documentos": [{"titulo": "pdf", "url": attachment_url}] if attachment else [],
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal",
            "categoria_fuente": category,
            "expediente": None,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se publica geometría vinculada al documento de planeamiento.",
        })
    if not rows:
        raise ValueError("Zegama planning page has no recognizable planning records")
    return rows


def _next_url(page: str, page_url: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    for link in soup.select("a[rel~=next][href], a[href]"):
        text = link.get_text(" ", strip=True).casefold()
        if link.get("rel") == ["next"] or text in {"siguiente", "next", "hurrengoa", "older", "más"}:
            candidate = urljoin(page_url, unescape(link["href"]))
            if candidate != page_url:
                return candidate
    return None


def _read_pages(
    start_url: str,
    parser: Callable[[str, str], list[dict[str, Any]]],
    fetch: Callable[[str], str],
    *,
    max_pages: int = 100,
) -> tuple[list[dict[str, Any]], int, bool]:
    records: dict[str, dict[str, Any]] = {}
    current: str | None = start_url
    visited: set[str] = set()
    pages = 0
    truncated = False
    host = urlparse(start_url).hostname
    while current:
        if current in visited or pages >= max_pages or urlparse(current).hostname != host:
            truncated = True
            break
        visited.add(current)
        try:
            page = fetch(current)
            page_rows = parser(page, current)
        except Exception:
            if pages == 0:
                raise
            truncated = True
            break
        pages += 1
        for record in page_rows:
            records.setdefault(record["id"], record)
        next_page = _next_url(page, current)
        if next_page in visited:
            truncated = True
            break
        current = next_page
    return list(records.values()), pages, truncated


class ZegamaAyuntamientoAdapter(AyuntamientoAdapter):
    """Captures the municipal announcement board and its official Gipuzkoa mirror."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.zegama.eus")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})

        def fetch(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            if response.url != url and urlparse(response.url).hostname != urlparse(url).hostname:
                raise ValueError(f"Unexpected redirect outside official source: {response.url}")
            return response.text

        sources = [
            (board_url, parse_municipal_page),
            (GIPUZKOA_EXPOSURE_BOARD, parse_gipuzkoa_page),
            (OPE_BOARD, parse_ope_page),
        ]
        union: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        for source_url, parser in sources:
            try:
                rows, visited_pages, source_truncated = _read_pages(source_url, parser, fetch)
            except Exception:
                truncated = True
                continue
            clicks += max(0, visited_pages - 1)
            truncated = truncated or source_truncated
            for row in rows:
                union.setdefault(row["id"], row)
                if row["fuente"] == "zegama_ope_gipuzkoa":
                    try:
                        detail = fetch(row["url"])
                        union[row["id"]] = parse_ope_detail(detail, row["url"], dict(row))
                    except Exception:
                        truncated = True
        return BoardResult(board_url=board_url, anuncios=list(union.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_PAGE, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = parse_planning_page(response.text)
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_PAGE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
