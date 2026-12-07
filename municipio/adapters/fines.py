"""Fines municipal notice boards: Gestiona plus the Diputación hosted mirror."""
from __future__ import annotations

import re
import json
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

GESTIONA_BOARD = "https://fines.sedelectronica.es/board/"
DIPALME_BOARD = (
    "https://www.fines.es/Servicios/cmsdipro/index.nsf/"
    "tablon_view_entidad.xsp?p=Fines"
)
# The Diputación documents this endpoint as the municipal archived-board view.
# It currently redirects to an authenticated staff login, so it is checked but
# never bypassed.
DIPALME_ARCHIVE = (
    "https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/"
    "VporEntidadCategoria/?OpenView&count=5000&RestrictToCategory=Ayuntamiento+de+Fines"
)
JUNTA_PLANNING_RECORD = "https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/10044"
MAX_DIPALME_PAGES = 100
USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131 Safari/537.36"


def _absolute(url: str, base: str) -> str:
    target = urljoin(base, url)
    parsed = urlparse(target)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError(f"Invalid source link: {url}")
    return target


def parse_dipalme_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one public CMSDIP board page, retaining every linked notice."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select('a[href*="tablon.xsp"][href*="documentId="]'):
        title = " ".join(anchor.get_text(" ", strip=True).split())
        href = anchor.get("href", "")
        match = re.search(r"(?:[?&])documentId=([A-Za-z0-9_-]+)", href, re.I)
        if not title or not match:
            continue
        document_id = match.group(1).upper()
        url = _absolute(href, page_url)
        if urlparse(url).hostname not in {"www.fines.es", "fines.es"}:
            continue
        parent = anchor.find_parent(class_="right1") or anchor.parent
        surrounding = [" ".join(x.get_text(" ", strip=True).split()) for x in parent.select("p")]
        # CMSDIP exposes source entity/office and source category/procedure as
        # separate text rows beside the title.
        origin = surrounding[0] if surrounding else ""
        classification = surrounding[1] if len(surrounding) > 1 else ""
        parts = [part.strip() for part in classification.split("-") if part.strip()]
        identity = f"dipalme-fines-{document_id}"
        rows[identity] = {
            "id": identity,
            "fuente": "dipalme_fines",
            "documento_id": document_id,
            "url": url,
            "titulo": title,
            "procedencia": origin,
            "categoria": parts[0] if parts else None,
            "procedimiento": " - ".join(parts[1:]) if len(parts) > 1 else None,
            "listado_url": page_url,
        }
    next_link = None
    for anchor in soup.select('a[href]'):
        label = " ".join(anchor.get_text(" ", strip=True).lower().split())
        if label in {"siguiente", "next", "›", ">"}:
            href = anchor.get("href", "")
            if href and href != "#":
                next_link = _absolute(href, page_url)
                break
    return list(rows.values()), next_link


def enrich_dipalme_notice(row: dict[str, Any], page: str) -> dict[str, Any]:
    """Add explicit detail metadata and attachment links from a notice page."""
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    row = dict(row)
    row["descripcion"] = None
    for key, pattern in (
        ("fecha_publicacion", r"(?:Fecha de publicación|Fecha publicación)\s*:?\s*(\d{1,2}/\d{1,2}/\d{4})"),
        ("fecha_fin", r"(?:Fecha fin|Fecha de caducidad)\s*:?\s*(\d{1,2}/\d{1,2}/\d{4})"),
    ):
        found = re.search(pattern, text, re.I)
        if found:
            day, month, year = found.group(1).split("/")
            row[key] = f"{int(year):04d}-{int(month):02d}-{int(day):02d}"
    for element in soup.select(".descripcion, .description, [class*=descripcion]"):
        value = " ".join(element.get_text(" ", strip=True).split())
        if value:
            row["descripcion"] = value
            break
    attachments = []
    for anchor in soup.select("a[href]"):
        href = _absolute(anchor["href"], row["url"])
        if urlparse(href).hostname not in {"www.fines.es", "fines.es", "www.dipalme.org", "dipalme.org"}:
            continue
        if href != row["url"] and ("/$file/" in href or re.search(r"\.(pdf|docx?|xlsx?|odt)(?:[?#]|$)", href, re.I)):
            attachments.append({"titulo": " ".join(anchor.get_text(" ", strip=True).split()), "url": href})
    if attachments:
        row["adjuntos"] = list({item["url"]: item for item in attachments}.values())
    return row


def read_dipalme_list(
    fetch: Callable[[str], str], source_url: str, *, max_pages: int = MAX_DIPALME_PAGES
) -> tuple[list[dict[str, Any]], int, bool]:
    """Follow every exposed Next page, returning rows, pages visited, and gaps."""
    rows: dict[str, dict[str, Any]] = {}
    visited: set[str] = set()
    page_url: str | None = source_url
    while page_url:
        if page_url in visited or len(visited) >= max_pages:
            return list(rows.values()), len(visited), True
        visited.add(page_url)
        page = fetch(page_url)
        entries, next_page = parse_dipalme_page(page, page_url)
        if not entries:
            return list(rows.values()), len(visited), True
        for entry in entries:
            rows.setdefault(entry["id"], entry)
        page_url = next_page
    return list(rows.values()), len(visited), False


def parse_junta_planning_record(page: str) -> dict[str, Any]:
    """Parse the Junta's official environmental record for Fines's partial plan."""
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    required = (
        "Resolución de admisión a trámite de la EAE relativa al plan parcial de ordenación urbana de Fines",
        "FINES",
        "EAE/AL/023/17",
    )
    if not all(value.lower() in text.lower() for value in required):
        raise ValueError("Junta planning record no longer matches the verified Fines plan")
    docs = []
    for row in soup.select("tr"):
        cells = [" ".join(cell.get_text(" ", strip=True).split()) for cell in row.select("th, td")]
        if not cells or not any("Documento" in cell for cell in cells):
            continue
        anchor = row.select_one('a[href*="downloadFile"]')
        if not anchor:
            continue
        preceding = " ".join(cells[:-1])
        date_match = re.search(r"(\d{2}/\d{2}/\d{4})", preceding)
        date_value = None
        if date_match:
            day, month, year = date_match.group(1).split("/")
            date_value = f"{year}-{month}-{day}"
        docs.append({
            "titulo": " ".join(cells[0].split()),
            "fecha_resolucion": date_value,
            "url": urljoin(JUNTA_PLANNING_RECORD, anchor["href"].split(";jsessionid")[0]),
        })
    if not docs:
        raise ValueError("Junta planning page no longer exposes its resolution documents")
    return {
        "id": "fines-proy-eae-al-023-17",
        "municipio": "Fines",
        "codigo_ine": "04044",
        "titulo": required[0],
        "tipo": "planeamiento_urbanistico",
        "fase": "evaluación ambiental estratégica; documento de alcance",
        "expediente": "EAE/AL/023/17",
        "fecha": None,
        "fecha_resolucion_admision": "2018-02-20",
        "fecha_resolucion_documento_alcance": "2019-01-31",
        "url": JUNTA_PLANNING_RECORD,
        "documentos": docs,
        "descripcion": "Registro oficial de resoluciones de evaluación ambiental estratégica relativo al plan parcial de ordenación urbana de Fines.",
        "source": "Junta de Andalucía",
        "origen": "registro_resoluciones_eae_planeamiento",
        "publication_ready": False,
        "geometry_status": "No geometry linked to this planning record",
        "lat": None,
        "lon": None,
        "geometry": None,
    }


class FinesAyuntamientoAdapter(AyuntamientoAdapter):
    """Read all accessible Fines board entries and the official legacy mirror."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        response = session.get(JUNTA_PLANNING_RECORD, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        row = parse_junta_planning_record(response.text)
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": JUNTA_PLANNING_RECORD, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    @staticmethod
    def _get(url: str, session: requests.Session) -> str:
        response = session.get(
            url,
            timeout=30,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            },
        )
        response.raise_for_status()
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != GESTIONA_BOARD.rstrip("/"):
            raise ValueError(f"Unexpected Fines Gestiona board URL: {board_url}")
        # Gestiona's Wicket board is read with the shared, cookie-aware reader.
        current = read_board(board_url)
        by_id = {row["id"]: row for row in current.anuncios}
        clicks = current.clicks
        truncated = current.truncated
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        def fetch_list(url: str) -> str:
            return self._get(url, session)

        try:
            mirror_rows, page_count, list_gap = read_dipalme_list(fetch_list, DIPALME_BOARD)
            clicks += page_count
            truncated = truncated or list_gap
            for entry in mirror_rows:
                try:
                    detail = fetch_list(entry["url"])
                    entry = enrich_dipalme_notice(entry, detail)
                except Exception:
                    truncated = True
                by_id.setdefault(entry["id"], entry)
        except Exception:
            truncated = True

        # Diputación's own documentation advertises public municipal archives,
        # but the Fines archive endpoint now serves an internal staff login.
        # Record this as a coverage gap; do not attempt authentication.
        try:
            archive = self._get(DIPALME_ARCHIVE, session)
            clicks += 1
            if "/names.nsf?login" in archive or 'name="username"' in archive:
                truncated = True
            else:
                archived, next_archive = parse_dipalme_page(archive, DIPALME_ARCHIVE)
                for entry in archived:
                    by_id.setdefault(entry["id"], entry)
                if archived or next_archive:
                    truncated = True  # archive parsing/list-page variant requires review
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)
