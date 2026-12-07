"""Public notice and planning feeds for Beniarbeig.

The municipal sede is Gestiona. ``read_anuncios`` delegates that board to the
shared Gestiona reader and unions the municipality's own public-exposure and
alcaldía-bando archives, both hosted by the official Diputación-supported
transparency portal.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://beniarbeig.sedelectronica.es/board/"
PUBLIC_EXPOSURE_URL = "https://transparencia.beniarbeig.es/informacion-de-relevancia-juridica/documentos-expuestos-a-informacion-publica/"
BANDOS_URL = "https://transparencia.beniarbeig.es/bandos-de-alcaldia/"
PLANNING_URL = "https://www.beniarbeig.es/lajuntament/urbanisme-pge-i-pop/"
_DMY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_WRITTEN_DATE = re.compile(
    r"\b(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|"
    r"septiembre|octubre|noviembre|diciembre)\s+de\s+(\d{4})\b", re.I
)
_MONTHS = {name: index for index, name in enumerate(
    ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
     "agosto", "septiembre", "octubre", "noviembre", "diciembre"), 1
)}


def _iso_dmy(text: str) -> str | None:
    match = _DMY.search(text)
    if not match:
        return None
    day, month, year = (int(value) for value in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _iso_document_date(text: str) -> str | None:
    value = _iso_dmy(text)
    if value:
        return value
    match = _WRITTEN_DATE.search(text)
    if not match:
        return None
    day, month, year = match.groups()
    try:
        return datetime(int(year), _MONTHS[month.lower()], int(day)).date().isoformat()
    except ValueError:
        return None


def _stable_id(source: str, url: str) -> str:
    digest = hashlib.sha256(f"{source}|{url}".encode("utf-8")).hexdigest()[:24]
    return f"beniarbeig-{source}-{digest}"


def parse_public_exposure(html: str, page_url: str = PUBLIC_EXPOSURE_URL) -> list[dict[str, Any]]:
    """Extract each explicitly linked BOP announcement in the official archive."""
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".entry-content")
    if content is None:
        raise ValueError("Public-exposure archive has no .entry-content")
    rows: dict[str, dict[str, Any]] = {}
    for heading in content.select("h2, h3"):
        title = heading.get_text(" ", strip=True)
        table = heading.find_next("table")
        if table is None or table.find_previous(["h2", "h3"]) is not heading:
            continue
        expediente_match = re.search(r"\bExpediente\s+([^\s–—]+)", title, re.I)
        expediente = expediente_match.group(1).rstrip(".") if expediente_match else None
        for tr in table.select("tr"):
            cells = tr.find_all(["td", "th"], recursive=False)
            if not cells:
                continue
            row_text = " ".join(cell.get_text(" ", strip=True) for cell in cells)
            for anchor in tr.select("a[href]"):
                label = anchor.get_text(" ", strip=True)
                if not re.search(r"\banuncio\b|bolet[ií]n oficial", label, re.I):
                    continue
                url = urljoin(page_url, anchor["href"])
                parsed = urlparse(url)
                if parsed.scheme != "https" or parsed.hostname != "transparencia.beniarbeig.es":
                    continue
                fecha = _iso_dmy(row_text)
                record = {
                    "id": _stable_id("exposicion", url),
                    "fuente_original": "Tablón municipal de documentos expuestos a información pública",
                    "url": url,
                    "titulo": title,
                    "expediente": expediente,
                    "procedimiento": "Exposición pública",
                    "categoria": "Documentos expuestos a información pública",
                    "descripcion": row_text,
                    "fecha_publicacion": fecha,
                    "adjuntos": [{"titulo": label, "url": url}],
                    "pagina_fuente": page_url,
                }
                rows.setdefault(record["id"], record)
    return list(rows.values())


def parse_bandos(html: str, page_url: str = BANDOS_URL) -> list[dict[str, Any]]:
    """Extract the published municipal bando archive, preserving document links."""
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".entry-content")
    if content is None:
        raise ValueError("Bando archive has no .entry-content")
    rows: dict[str, dict[str, Any]] = {}
    for paragraph in content.select("p"):
        anchor = paragraph.select_one("a[href]")
        title = paragraph.get_text(" ", strip=True)
        if not anchor or not re.search(r"\bbando\b", title, re.I):
            continue
        url = urljoin(page_url, anchor["href"])
        if urlparse(url).hostname != "transparencia.beniarbeig.es":
            continue
        date = _iso_document_date(title)
        rows.setdefault(
            _stable_id("bando", url),
            {
                "id": _stable_id("bando", url),
                "fuente_original": "Archivo municipal de Bandos de Alcaldía",
                "url": url,
                "titulo": title,
                "categoria": "Bandos de Alcaldía",
                "fecha_documento": date,
                "adjuntos": [{"titulo": title, "url": url}],
                "pagina_fuente": page_url,
            },
        )
    return list(rows.values())


def _fetch_html(url: str) -> str:
    response = requests.get(url, timeout=30, headers={"User-Agent": "homes-municipio-beniarbeig/1.0"})
    response.raise_for_status()
    if urlparse(response.url).hostname != urlparse(url).hostname:
        raise ValueError(f"Unexpected redirect for official source {url}")
    return response.text


class BeniarbeigAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        rows = list(board.anuncios)
        seen = {str(row.get("id")) for row in rows}
        by_expediente_date: dict[tuple[str, str], dict[str, Any]] = {}
        for row in rows:
            if row.get("expediente") and row.get("fecha_publicacion"):
                by_expediente_date[(str(row["expediente"]), str(row["fecha_publicacion"]))] = row
        truncated = board.truncated
        pages = 0
        for url, parser in ((PUBLIC_EXPOSURE_URL, parse_public_exposure), (BANDOS_URL, parse_bandos)):
            try:
                html = _fetch_html(url)
                pages += 1
                page_rows = parser(html, url)
                # The two verified archive pages are currently single-page. If a
                # next-page link appears, keep this capture and mark it partial.
                soup = BeautifulSoup(html, "html.parser")
                next_links = soup.select('a[rel="next"], .pagination a.next, a.next.page-numbers')
                if next_links:
                    truncated = True
                for row in page_rows:
                    key = (str(row.get("expediente") or ""), str(row.get("fecha_publicacion") or ""))
                    existing = by_expediente_date.get(key) if all(key) else None
                    if existing:
                        attachments = existing.setdefault("adjuntos", [])
                        for attachment in row.get("adjuntos", []):
                            if attachment not in attachments:
                                attachments.append(attachment)
                        urls = existing.setdefault("fuentes_urls", [existing.get("url")])
                        for source_url in (row.get("url"), row.get("pagina_fuente")):
                            if source_url and source_url not in urls:
                                urls.append(source_url)
                        continue
                    if row["id"] not in seen:
                        seen.add(row["id"])
                        rows.append(row)
                        if all(key):
                            by_expediente_date[key] = row
            except Exception:
                # A failed archive must not erase the successfully read board or
                # the other archive; runner state records this as incomplete.
                truncated = True
        return BoardResult(board_url=board.board_url, anuncios=rows, clicks=board.clicks + pages, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    @staticmethod
    def _planning_records(html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        main = soup.select_one(".entry-content") or soup
        records = []
        for heading in main.select("h2"):
            title = heading.get_text(" ", strip=True)
            if "Pla General Estructural" in title:
                key, date, agreement = "pge", "2023-02-21", "2023-05-11"
                description = "Pla General Estructural del municipi; ordena el terme municipal complet."
            elif "Pla Ordenació Pormenoritzada" in title:
                key, date, agreement = "pop", "2023-05-17", "2023-07-24"
                description = "Pla d'Ordenació Pormenoritzada; desenvolupa l'ordenació estructural i regula l'ús detallat del sòl i l'edificació."
            else:
                continue
            following = heading.find_next_sibling()
            block = []
            while following and following.name not in {"h2", "h3"}:
                block.append(following)
                following = following.find_next_sibling()
            source_link = None
            for element in block:
                for anchor in element.select("a[href]"):
                    if "dip-alicante.es/bop2/" in anchor["href"]:
                        source_link = anchor["href"]
                if source_link is None:
                    match = re.search(r"https://www\.dip-alicante\.es/bop2/\S+\.pdf", element.get_text(" ", strip=True))
                    if match:
                        source_link = match.group(0)
            if not source_link:
                raise ValueError(f"Missing official BOP publication for {key}")
            records.append({
                "id": f"beniarbeig-plan-{key}",
                "municipio": "Beniarbeig",
                "codigo_ine": "03026",
                "titulo": title,
                "tipo": "planeamiento_urbanistico",
                "descripcion": description,
                "fecha_acuerdo": date,
                "fecha_publicacion": agreement,
                "url": source_link,
                "source": "ayuntamiento",
                "origen": "inventario_planeamiento_municipal",
                "publication_ready": False,
                "geometry_status": "unavailable",
            })
        if len(records) != 2:
            raise ValueError(f"Expected official PGE and POP records; found {len(records)}")
        return records

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        page = _fetch_html(PLANNING_URL)
        return self._write(out_jsonl, self._planning_records(page))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
