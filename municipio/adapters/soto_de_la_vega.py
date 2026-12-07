"""Official Soto de la Vega planning document inventory."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


SOURCE = "https://www.aytosotodelavega.org/informacion-urbanistica/"
MUNICIPAL_HOST = "www.aytosotodelavega.org"
BANDO_ARCHIVE = "https://www.aytosotodelavega.org/bandos/"
BULLETIN_ARCHIVE = "https://www.aytosotodelavega.org/boletines/"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_SPANISH_DATE = re.compile(r"\b(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+de\s+(\d{4})\b", re.I)


def _iso_date(value: str) -> str | None:
    match = _SPANISH_DATE.search(value)
    if not match:
        return None
    from datetime import date

    try:
        return date(int(match[3]), MONTHS[match[2].lower()], int(match[1])).isoformat()
    except ValueError:
        return None


def parse_municipal_archive(page: str, archive_url: str, category: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one exposed WordPress archive page and its offered next page."""
    soup = BeautifulSoup(page, "html.parser")
    heading = soup.select_one("h1, .elementor-heading-title")
    heading_text = heading.get_text(" ", strip=True).casefold() if heading else ""
    expected_heading = "bandos" if category == "Bandos" else "boletín informativo"
    if expected_heading not in heading_text:
        raise ValueError(f"Expected {category} archive heading missing")
    rows: list[dict[str, Any]] = []
    for article in soup.select("article"):
        anchor = article.select_one("h2 a[href], h3 a[href], h1 a[href]")
        if not anchor:
            continue
        target = urljoin(archive_url, anchor["href"])
        if urlparse(target).hostname != MUNICIPAL_HOST:
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        date_text = " ".join(node.get_text(" ", strip=True) for node in article.select(".wpr-grid-item-date"))
        description = " ".join(node.get_text(" ", strip=True) for node in article.select(".wpr-grid-item-excerpt"))
        attachments: dict[str, dict[str, str]] = {}
        for link in article.select("a[href]"):
            href = urljoin(archive_url, link["href"])
            if urlparse(href).hostname == MUNICIPAL_HOST and urlparse(href).path.lower().endswith((".pdf", ".jpg", ".jpeg", ".png")):
                attachments.setdefault(href, {"titulo": link.get_text(" ", strip=True), "url": href})
        for image in article.select("img[src]"):
            href = urljoin(archive_url, image["src"])
            if urlparse(href).hostname == MUNICIPAL_HOST:
                attachments.setdefault(href, {"titulo": image.get("alt", ""), "url": href})
        rows.append({
            "id": "soto-de-la-vega-" + ("bando-" if category == "Bandos" else "boletin-") + hashlib.sha256(target.encode()).hexdigest()[:18],
            "fuente_publicacion": "archivo_bandos" if category == "Bandos" else "boletin_informativo_municipal",
            "sede": MUNICIPAL_HOST,
            "titulo": title,
            "fecha_publicacion": _iso_date(date_text),
            "categoria": category,
            "descripcion": description or None,
            "url": target,
            "adjuntos": list(attachments.values()),
        })
    next_anchor = soup.select_one("a.wpr-load-more-btn[href]")
    next_url = urljoin(archive_url, next_anchor["href"]) if next_anchor else None
    return rows, next_url


def read_municipal_archive(
    archive_url: str,
    category: str,
    *,
    fetch=None,
    max_pages: int = 100,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read every page offered by the official archive; report all gaps."""
    if fetch is None:
        def fetch(url: str) -> str:
            response = requests.get(url, timeout=30, headers={"User-Agent": "homes-municipio-soto-de-la-vega/1.0"})
            response.raise_for_status()
            if urlparse(response.url).hostname != MUNICIPAL_HOST:
                raise ValueError("Unexpected redirect from municipal archive")
            return response.text

    rows_by_url: dict[str, dict[str, Any]] = {}
    url = archive_url
    visited: set[str] = set()
    truncated = False
    while url:
        if url in visited:
            truncated = True
            break
        if len(visited) >= max_pages:
            truncated = True
            break
        visited.add(url)
        try:
            page_rows, next_url = parse_municipal_archive(fetch(url), url, category)
        except Exception:
            truncated = True
            break
        for row in page_rows:
            rows_by_url.setdefault(row["url"], row)
        url = next_url
    return list(rows_by_url.values()), len(visited), truncated


def parse_planning_inventory(page: str, source_url: str = SOURCE) -> list[dict[str, Any]]:
    """Extract the published revision and its official document links.

    The page is an inventory for the currently published revision, not a
    dated chronology. Dates are therefore left unset.
    """
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    if "INFORMACIÓN URBANISTICA" not in text.upper() or "266/2023" not in text:
        raise ValueError("Municipal planning inventory or expediente 266/2023 not present")

    documents: dict[str, dict[str, str]] = {}
    official_archive = None
    for anchor in soup.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        target = urljoin(source_url, anchor["href"])
        parsed = urlparse(target)
        if title.upper().startswith("ARCHIVO DE PLANEAMIENTO URBANÍSTICO") and parsed.hostname == "servicios.jcyl.es":
            official_archive = target
        elif parsed.hostname == MUNICIPAL_HOST and parsed.path.lower().endswith(".pdf"):
            documents.setdefault(target, {"titulo": title or parsed.path.rsplit("/", 1)[-1], "url": target})

    if not official_archive or not documents:
        raise ValueError("Planning archive link or municipal plan documents missing")

    identity = "266/2023|" + SOURCE
    record_id = "soto-de-la-vega-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:16]
    return [{
        "id": record_id,
        "municipio": "Soto de la Vega",
        "codigo_ine": "24166",
        "titulo": "Revisión de las Normas Urbanísticas Municipales de Soto de la Vega",
        "tipo": "planeamiento_urbanistico",
        "fase": "información pública",
        "fecha": None,
        "fecha_publicacion": None,
        "url": source_url,
        "url_archivo_planeamiento_vigente": official_archive,
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_municipal",
        "expediente": "266/2023",
        "descripcion": "Revisión de las Normas Urbanísticas Municipales y su Estudio Ambiental Estratégico.",
        "documentos": list(documents.values()),
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría asociada a un proyecto concreto.",
    }]


class SotoDeLaVegaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.aytosotodelavega.org")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(SOURCE, timeout=30, headers={"User-Agent": "homes-municipio-soto-de-la-vega/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != MUNICIPAL_HOST:
            raise ValueError("Unexpected redirect from municipal planning inventory")
        rows = parse_planning_inventory(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SOURCE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the Gestiona board and the municipality's dedicated archives."""
        rows: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
            pages += board.clicks + 1
            truncated |= board.truncated
            for row in board.anuncios:
                rows.setdefault(row["url"], row)
        except Exception:
            truncated = True
        for archive_url, category in ((BANDO_ARCHIVE, "Bandos"), (BULLETIN_ARCHIVE, "Boletín Informativo")):
            archive_rows, archive_pages, archive_truncated = read_municipal_archive(archive_url, category)
            pages += archive_pages
            truncated |= archive_truncated
            for row in archive_rows:
                rows.setdefault(row["url"], row)
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages - 3), truncated=truncated)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
