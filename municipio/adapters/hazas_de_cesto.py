"""Capture the official Hazas de Cesto notice board and its municipal archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://hazasdecesto.sedelectronica.es/board/"
ARCHIVE_URL = "https://aytohazasdecesto.es/anuncios/"
PLANNING_URL = "https://aytohazasdecesto.es/normas-subsidiarias/"
OFFICIAL_HOSTS = {"aytohazasdecesto.es", "www.aytohazasdecesto.es"}
_DATE = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})\s*$")
_EXPEDIENTE = re.compile(r"\bexpediente\s*(?:n[úu]m(?:ero)?\.?\s*)?[:#º°-]?\s*([\w./-]+)", re.I)


def _iso_day(value: str) -> str | None:
    match = _DATE.match(value or "")
    if not match:
        return None
    day, month, raw_year = match.groups()
    year = int(raw_year)
    if len(raw_year) == 2:
        year += 2000 if year < 70 else 1900
    try:
        return date(year, int(month), int(day)).isoformat()
    except ValueError:
        return None


def _safe_official_url(url: str, base: str) -> str | None:
    absolute = urljoin(base, url).split("#", 1)[0]
    parsed = urlparse(absolute)
    if parsed.scheme != "https" or not parsed.hostname:
        return None
    return absolute


def parse_archive_page(source_html: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse all rows in the municipal notice archive and expose its next page."""
    soup = BeautifulSoup(source_html, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    content = soup.select_one(".entry-content") or soup
    for row in content.select("table tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        if len(cells) < 2:
            continue
        values = [cell.get_text(" ", strip=True) for cell in cells]
        published = _iso_day(values[0])
        title = values[1].strip()
        if not title or title.lower() in {"fecha", "anuncio", "documento"}:
            continue
        attachments = []
        for link in row.select("a[href]"):
            target = _safe_official_url(link["href"], page_url)
            if target:
                attachments.append({"titulo": link.get_text(" ", strip=True) or title, "url": target})
        # A row's first linked document is its stable primary identity. Where a
        # row has no document, its source page, date and title form the identity.
        identity = attachments[0]["url"] if attachments else f"{page_url}|{published or ''}|{title}"
        record_id = "hazas-cesto-aviso-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        expediente_match = _EXPEDIENTE.search(title)
        records.setdefault(record_id, {
            "id": record_id,
            "fuente": "bandos_anuncios_municipales",
            "sede": "aytohazasdecesto.es",
            "url": page_url,
            "titulo": title,
            "fecha_publicacion": published,
            "expediente": expediente_match.group(1).rstrip(".") if expediente_match else None,
            "adjuntos": attachments,
            "categoria": None,
            "procedimiento": None,
            "descripcion": None,
        })

    next_page = None
    for link in soup.select('a[rel~="next"][href], .pagination a[href], .nav-links a[href]'):
        label = " ".join(link.get_text(" ", strip=True).lower().split())
        if "next" in link.get("rel", []) or label in {"siguiente", "older posts", "older", "next", "→", "›"}:
            candidate = _safe_official_url(link["href"], page_url)
            if candidate and urlparse(candidate).hostname in OFFICIAL_HOSTS:
                next_page = candidate
                break
    return list(records.values()), next_page


class HazasDeCestoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://aytohazasdecesto.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the current Gestiona board with the town hall's full archive."""
        rows: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        try:
            board = read_board(board_url, delay_s=0)
            clicks += board.clicks
            truncated = board.truncated
            for record in board.anuncios:
                rows.setdefault(record["id"], record)
        except Exception:
            # Keep the municipal archive available if the live board has a
            # temporary failure; state remains incomplete until both are read.
            truncated = True

        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-hazas-de-cesto/1.0"})
        current: str | None = ARCHIVE_URL
        seen: set[str] = set()
        page_count = 0
        while current and page_count < 100:
            canonical = current.split("#", 1)[0]
            if canonical in seen:
                truncated = True
                break
            seen.add(canonical)
            try:
                response = session.get(canonical, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname not in OFFICIAL_HOSTS:
                    raise ValueError(f"archive redirected off official host: {response.url}")
                page_rows, next_page = parse_archive_page(response.text, response.url)
            except Exception:
                truncated = True
                break
            if not page_rows:
                # The archive is known to have a table. An empty parsed page
                # could mean a site redesign, so it cannot certify completeness.
                truncated = True
                break
            for record in page_rows:
                rows.setdefault(record["id"], record)
            page_count += 1
            if current != ARCHIVE_URL:
                clicks += 1
            current = next_page
        if current:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def parse_projects(source_html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(source_html, "html.parser")
        content = soup.select_one(".entry-content")
        heading = content.find(lambda tag: tag.name in {"h2", "h3", "h4"} and "normas subsidiarias" in tag.get_text(" ", strip=True).lower()) if content else None
        if not heading:
            raise ValueError("Official planning inventory no longer exposes the Normas Subsidiarias")
        attachments = []
        for link in content.select("a[href]"):
            target = _safe_official_url(link["href"], PLANNING_URL)
            if target and "/wp-content/uploads/" in urlparse(target).path:
                attachments.append({"titulo": link.get_text(" ", strip=True) or "Documento de planeamiento", "url": target})
        if not attachments:
            raise ValueError("Normas Subsidiarias page has no official planning documents")
        record_id = "hazas-cesto-plan-" + hashlib.sha256(PLANNING_URL.encode()).hexdigest()[:20]
        return [{
            "id": record_id,
            "municipio": "Hazas de Cesto",
            "codigo_ine": "39031",
            "titulo": "Normas subsidiarias de planeamiento del término municipal de Hazas de Cesto",
            "tipo": "Normas subsidiarias de planeamiento",
            "url": PLANNING_URL,
            "documentos": attachments,
            "source": "ayuntamiento",
            "origen": "inventario_municipal_planeamiento",
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_aprob": None,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se ofrece geometría vinculada al instrumento",
        }]

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": "homes-municipio-hazas-de-cesto/1.0"})
        response.raise_for_status()
        return self._write(out_jsonl, self.parse_projects(response.text))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
