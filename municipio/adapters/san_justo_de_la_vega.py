"""Read San Justo de la Vega's Gestiona board and municipal web archive.

The official site has an additional, separate Tablón de Anuncios archive. The
shared Gestiona reader captures the live seat board; this adapter captures the
municipal archive and returns the deduplicated union.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


MUNICIPAL_BOARD = "https://www.aytosanjustodelavega.es/ayuntamiento/tablon-de-anuncios/"
PLANNING_SOURCE = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
    "?bInfoPublica=N&municipio=148&provincia=24"
)
SITE_HOST = "www.aytosanjustodelavega.es"
PLANNING_HOST = "servicios.jcyl.es"
USER_AGENT = "homes-municipio-san-justo-de-la-vega/1.0"
MAX_ARCHIVE_PAGES = 25
MAX_ARCHIVE_RECORDS = 500
_MONTHS = {
    month.lower(): index
    for index, month in enumerate(
        ("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec").split(), 1
    )
}


def _iso_date(text: str) -> str | None:
    match = re.search(r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})\s+(\d{1,2})\s+\d{2}:\d{2}:\d{2}\s+[A-Z]+\s+(\d{4})\b", text)
    if not match:
        return None
    month, day, year = match.groups()
    number = _MONTHS.get(month.lower())
    if not number:
        return None
    return f"{int(year):04d}-{number:02d}-{int(day):02d}"


def _key_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value.casefold())
    return " ".join("".join(c for c in normalized if not unicodedata.combining(c)).split())


def _iso_dmy(value: str) -> str | None:
    if not value.strip():
        return None
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_planning_inventory(html: str, source_url: str = PLANNING_SOURCE) -> list[dict]:
    """Parse the official Castilla y León archive listing for INE 24148."""
    soup = BeautifulSoup(html, "html.parser")
    if "Código INE: 24148" not in soup.get_text(" ", strip=True):
        raise ValueError("Planning inventory does not identify San Justo de la Vega (INE 24148)")
    table = next((t for t in soup.select("table") if len(t.select("tr")) > 1), None)
    if table is None:
        raise ValueError("Planning inventory table not found")
    headings = [c.get_text(" ", strip=True).lower() for c in table.select("tr")[0].select("th,td")]
    expected = ("libro", "instrumento", "fecha de publicación", "fecha de acuerdo", "título")
    if not all(any(label in heading for heading in headings) for label in expected):
        raise ValueError("Unexpected planning inventory columns")
    rows = []
    for tr in table.select("tr")[1:]:
        cells = [c.get_text(" ", strip=True) for c in tr.select("th,td")]
        if len(cells) < 5 or not cells[4]:
            continue
        links = []
        for anchor in tr.select("a[href]"):
            target = urljoin(source_url, anchor["href"])
            if urlparse(target).hostname == PLANNING_HOST and "/PlanPublica/" in urlparse(target).path:
                if "openDocuIndice.do" in target or "ldoc_files.do" in target:
                    links.append({"titulo": "Índice/documentación del instrumento", "url": target})
        document_id_match = next(
            (re.search(r"[?&]cDocId=(\d+)", item["url"]) for item in links if "cDocId=" in item["url"]),
            None,
        )
        stable_identity = document_id_match.group(1) if document_id_match else "|".join(cells[:5])
        identity = hashlib.sha256(stable_identity.encode("utf-8")).hexdigest()[:20]
        rows.append({
            "id": f"san-justo-plau-{identity}",
            "municipio": "San Justo de la Vega",
            "codigo_ine": "24148",
            "provincia": "León",
            "titulo": cells[4],
            "tipo": "planeamiento_urbanistico" if cells[0] == "PU" else "ordenacion_territorial",
            "libro": cells[0],
            "instrumento": cells[1],
            "fecha_publicacion": _iso_dmy(cells[2]),
            "fecha_acuerdo": _iso_dmy(cells[3]),
            "url": source_url,
            "source": "Junta de Castilla y León",
            "origen": "archivo_planeamiento_urbanistico",
            "documentos": links,
            "publication_ready": False,
            "geometry_status": "No se publica geometría asociada en este inventario",
        })
    if not rows:
        raise ValueError("No planning instruments found in official inventory")
    return rows


def _listing_rows(html: str, page_url: str) -> tuple[list[dict], list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for heading in soup.select("h3"):
        anchor = heading.find("a", href=True)
        title = anchor.get_text(" ", strip=True) if anchor else heading.get_text(" ", strip=True)
        target = urljoin(page_url, anchor["href"]) if anchor else ""
        parsed = urlparse(target)
        if parsed.hostname != SITE_HOST or not parsed.path.startswith("/_contenidos/tablon-de-anuncios/"):
            continue
        date_text = ""
        sibling = heading.find_next_sibling()
        for _ in range(4):
            if sibling is None:
                break
            text = sibling.get_text(" ", strip=True)
            if "fecha de publicación" in text.lower():
                date_text = text
                break
            sibling = sibling.find_next_sibling()
        rows.append({"titulo": title, "url": target.split("#", 1)[0], "fecha_publicacion": _iso_date(date_text)})

    next_pages = []
    for anchor in soup.select(".pagination a[href]"):
        target = urljoin(page_url, anchor["href"])
        if urlparse(target).hostname == SITE_HOST and urlparse(target).path.startswith("/ayuntamiento/tablon-de-anuncios/"):
            next_pages.append(target)
    return rows, next_pages


def _enrich_archive_record(record: dict, *, get=requests.get) -> dict:
    response = get(record["url"], timeout=30, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    if urlparse(response.url).hostname != SITE_HOST:
        raise ValueError("Unexpected redirect from municipal announcement article")
    soup = BeautifulSoup(response.text, "html.parser")
    text = soup.get_text(" ", strip=True)
    published = _iso_date(text) or record.get("fecha_publicacion")
    attachments = []
    for anchor in soup.select("a[href]"):
        url = urljoin(record["url"], anchor["href"])
        parsed = urlparse(url)
        if parsed.hostname == SITE_HOST and (
            "/galerias/descargas/" in parsed.path
            or re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods|zip)$", parsed.path, re.I)
        ):
            attachments.append({"titulo": anchor.get_text(" ", strip=True) or record["titulo"], "url": url})
    identity = hashlib.sha256(record["url"].encode()).hexdigest()[:20]
    return {
        "id": f"san-justo-web-{identity}",
        "fuente_original": "tablon_web_municipal",
        "url": record["url"],
        "titulo": record["titulo"],
        "fecha_publicacion": published,
        "descripcion": text[:4000],
        "adjuntos": attachments,
    }


def read_municipal_archive(board_url: str, *, get=requests.get) -> BoardResult:
    """Read the official website archive and its exposed listing pagination."""
    pages = [MUNICIPAL_BOARD]
    seen_pages: set[str] = set()
    by_url: dict[str, dict] = {}
    truncated = False
    page_count = 0
    while pages:
        page_url = pages.pop(0)
        if page_url in seen_pages:
            truncated = True
            break
        seen_pages.add(page_url)
        page_count += 1
        if page_count > MAX_ARCHIVE_PAGES:
            truncated = True
            break
        try:
            response = get(page_url, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            entries, next_pages = _listing_rows(response.text, page_url)
        except Exception:
            truncated = True
            break
        for entry in entries:
            by_url.setdefault(entry["url"], entry)
        if any(url in seen_pages for url in next_pages):
            truncated = True
        pages.extend(url for url in next_pages if url not in seen_pages and url not in pages)
        if len(by_url) > MAX_ARCHIVE_RECORDS:
            truncated = True
            break

    enriched = []
    for entry in list(by_url.values())[:MAX_ARCHIVE_RECORDS]:
        try:
            enriched.append(_enrich_archive_record(entry, get=get))
        except Exception:
            truncated = True
    return BoardResult(board_url=board_url, anuncios=enriched, clicks=page_count, truncated=truncated)


def _dedupe(rows: list[dict]) -> list[dict]:
    output = []
    seen = set()
    for row in rows:
        title = _key_text(str(row.get("titulo") or ""))
        date = row.get("fecha_publicacion") or ""
        key = (title, date) if title and date else (row.get("url"),)
        if key in seen:
            continue
        seen.add(key)
        output.append(row)
    return output


class SanJustoDeLaVegaAdapter(AyuntamientoAdapter):
    """Capture all exposed municipal board notices from both official lists."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        seat = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
        archive = read_municipal_archive(board_url)
        return BoardResult(
            board_url=board_url,
            anuncios=_dedupe(seat.anuncios + archive.anuncios),
            clicks=seat.clicks + archive.clicks,
            truncated=seat.truncated or archive.truncated,
        )

    @staticmethod
    def _empty(path: Path) -> dict[str, int | str]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        response = requests.get(PLANNING_SOURCE, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != PLANNING_HOST:
            raise ValueError("Unexpected redirect from official planning inventory")
        rows = parse_planning_inventory(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_SOURCE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
