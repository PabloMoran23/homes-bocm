"""Cistierna municipal notice boards and Castilla y León planning archive."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse
import json

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URL = "https://cistierna.sedelectronica.es/board/"
ARCHIVE_URL = "https://www.cistierna.es/documentos/?tax%5Bwpdmcategory%5D=tablon-de-edictos"
PLAU_URL = "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=056"
USER_AGENT = "homes-municipio-cistierna/1.0"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DMY = re.compile(r"(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+),?\s+(\d{4})", re.I)


def _iso_date(value: str) -> str | None:
    """Convert only dates explicitly rendered by the source."""
    text = value.strip()
    try:
        if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", text):
            d, m, y = (int(part) for part in text.split("/"))
            return date(y, m, d).isoformat()
    except ValueError:
        return None
    match = _DMY.search(text)
    if not match:
        return None
    month = MONTHS.get(match.group(2).lower())
    if month is None:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_edictos_page(page: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse one page of the municipal site's historical Tablón de Edictos."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict] = []
    for row in soup.select("tr.__dt_row"):
        title_link = row.select_one("a.package-title[href]")
        if not title_link:
            continue
        title = title_link.get_text(" ", strip=True)
        source_url = urljoin(page_url, title_link["href"])
        if urlparse(source_url).hostname != "www.cistierna.es" or not title:
            continue
        category = row.select_one("a.sbyc")
        date_el = row.select_one(".__dt_update_date")
        date_value = date_el.get_text(" ", strip=True) if date_el else ""
        download = row.select_one("a[data-downloadurl]")
        attachment_url = urljoin(page_url, download["data-downloadurl"]) if download else None
        identity = hashlib.sha256(source_url.split("?", 1)[0].encode()).hexdigest()[:20]
        records.append({
            "id": f"cistierna-archivo-{identity}",
            "fuente": "archivo_tablon_edictos_cistierna",
            "sede": "www.cistierna.es",
            "url": source_url,
            "titulo": title,
            "fecha_publicacion": _iso_date(date_value),
            "categoria": category.get_text(" ", strip=True) if category else None,
            "adjuntos": ([{"titulo": download.get_text(" ", strip=True) or "Documento", "url": attachment_url}]
                         if attachment_url else []),
        })
    if not records:
        raise ValueError("municipal edict archive page contains no recognized notice rows")

    next_url = None
    for link in soup.select("a[href]"):
        label = " ".join((link.get_text(" ", strip=True), str(link.get("aria-label") or ""),
                          " ".join(link.get("class", [])))).lower()
        if any(token in label for token in ("siguiente", "next", "older")):
            candidate = urljoin(page_url, link["href"])
            if (candidate != page_url and urlparse(candidate).hostname == "www.cistierna.es"
                    and urlparse(candidate).path.startswith("/documentos")):
                next_url = candidate
                break
    return records, next_url


def parse_plau_page(page: str, source_url: str = PLAU_URL) -> list[dict]:
    """Extract the municipality's published planning register, retaining source fields."""
    soup = BeautifulSoup(page, "html.parser")
    table = next((t for t in soup.select("table") if t.select_one("tr")), None)
    if table is None:
        raise ValueError("PLAU returned no document table")
    rows = table.select("tr")
    if not rows or "Título" not in rows[0].get_text(" ", strip=True):
        raise ValueError("PLAU document table header changed")
    result = []
    for row in rows[1:]:
        cells = row.find_all("td", recursive=False)
        if len(cells) < 5:
            continue
        values = [cell.get_text(" ", strip=True) for cell in cells[:5]]
        libro, instrument, pub_date, agreement_date, title = values
        if not title:
            continue
        id_link = row.select_one('a[href*="openDocuIndice.do"], a[href*="ldoc_files.do"]')
        document_id_match = re.search(r"cDocId=(\d+)", id_link["href"]) if id_link else None
        document_id = document_id_match.group(1) if document_id_match else hashlib.sha256(
            "|".join(values).encode()).hexdigest()[:20]
        links = []
        for link in row.select('a[href*="openDocuIndice.do"], a[href*="ldoc_files.do"]'):
            links.append({"titulo": "Documento PLAU", "url": urljoin(source_url, link["href"])})
        result.append({
            "id": f"cistierna-plau-{document_id}", "municipio": "Cistierna", "codigo_ine": "24056",
            "titulo": title, "tipo": "planeamiento_urbanistico", "libro": libro,
            "instrumento": instrument, "fecha_publicacion": _iso_date(pub_date),
            "fecha_acuerdo": _iso_date(agreement_date), "url": source_url,
            "documentos": links, "source": "Archivo de Planeamiento Urbanístico y Ordenación del Territorio (Junta de Castilla y León)",
            "origen": "archivo_planeamiento_municipal", "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not result:
        raise ValueError("PLAU returned no Cistierna planning entries")
    return result


class CistiernaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Return the active Gestiona board plus all pages in the official archive."""
        board = read_board(board_url, delay_s=0.2)
        rows = []
        for item in board.anuncios:
            record = dict(item)
            if record.get("documento_id") and record.get("url"):
                record["adjuntos"] = [{"titulo": "Documento del anuncio", "url": record["url"]}]
            rows.append(record)
        truncated = board.truncated
        clicks = board.clicks
        visited: set[str] = set()
        current: str | None = ARCHIVE_URL
        while current:
            if current in visited or len(visited) >= 50:
                truncated = True
                break
            visited.add(current)
            try:
                response = requests.get(current, timeout=30, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                if urlparse(response.url).hostname != "www.cistierna.es":
                    raise ValueError("unexpected archive redirect")
                archive_rows, next_url = parse_edictos_page(response.text, response.url)
            except Exception:
                truncated = True
                break
            rows.extend(archive_rows)
            clicks += 1
            current = next_url

        # A normalized title/date key removes notices mirrored between the current board and archive.
        deduped: dict[tuple[str, str], dict] = {}
        for row in rows:
            key = (re.sub(r"\W+", " ", str(row.get("titulo", "")).casefold()).strip(),
                   str(row.get("fecha_publicacion") or ""))
            if key not in deduped:
                deduped[key] = row
        return BoardResult(board_url=board_url, anuncios=list(deduped.values()), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path):
        response = requests.get(PLAU_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = parse_plau_page(response.text, response.url)
        self._write(out_jsonl, rows)
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "municipal_planning_register"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        self._write(out_jsonl, [])
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> None:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
