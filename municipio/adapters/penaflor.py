"""Peñaflor eTablón reader and official PBOM document inventory."""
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

BOARD_URL = "https://sede.penaflor.es/tablon-1.0/do/entradaPublica?ine=41074"
PBOM_URL = "https://xn--nuevoplandepeaflor-z0b.es/"
USER_AGENT = "homes-municipio-penaflor/1.0"
DATE_FORMAT = "%d/%m/%Y"


def _text(node) -> str:
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)) if node else ""


def _date(value: str) -> str | None:
    value = (value or "").strip()
    if not value:
        return None
    for fmt in ("%d/%m/%Y %H:%M:%S", DATE_FORMAT):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _record_from_row(row, board_url: str) -> dict:
    cells = row.find_all("td", recursive=False)
    if len(cells) < 12:
        raise ValueError("eTablón row has an unexpected number of columns")
    ine = _text(cells[0])
    ref = _text(cells[1])
    category = _text(cells[2])
    document_url = urljoin(board_url, _text(cells[3]))
    title = _text(cells[5])
    origin = _text(cells[6])
    publication_raw = _text(cells[7])
    permanent_token = _text(cells[9])
    expiry_raw = _text(cells[10])
    if ine != "41074" or not ref or not title or not document_url:
        raise ValueError("eTablón row lacks municipal identity, reference, title, or document URL")
    parsed_document_url = urlparse(document_url)
    if parsed_document_url.hostname != "sede.penaflor.es" or not parsed_document_url.path.startswith("/tablon-1.0/servlet/"):
        raise ValueError("eTablón row contains an unexpected document URL")
    date_match = re.search(r"\b(?:Exp(?:ediente|te)?\.?\s*(?:n[ºo.]*)?\s*:?\s*)([A-Z0-9][A-Z0-9./_-]+)", title, re.I)
    permanent_url = (
        urljoin(board_url, "/tablon-1.0/servlet/obtenerDocumentoUrlPermanente?pid=" + permanent_token)
        if permanent_token else None
    )
    return {
        "id": f"penaflor-edict-41074-{ref}",
        "fuente": "penaflor_etablon",
        "sede": "sede.penaflor.es",
        "documento_id": ref,
        "url": document_url,
        "url_permanente": permanent_url,
        "board_url": board_url,
        "titulo": title,
        "descripcion": title,
        "fecha_publicacion": _date(publication_raw),
        "fecha_publicacion_original": publication_raw or None,
        "fecha_fin": _date(expiry_raw),
        "fecha_fin_original": expiry_raw or None,
        "expediente": date_match.group(1) if date_match else None,
        "categoria": category or None,
        "origen": origin or None,
        "adjuntos": [{"titulo": "Edicto oficial (PDF)", "url": document_url}],
    }


def parse_board_page(page: str, board_url: str) -> tuple[list[dict], str | None, int | None]:
    """Return every row, next-page URL, and source-reported total for one page."""
    soup = BeautifulSoup(page, "html.parser")
    grid = soup.select_one("table#row")
    if grid is None:
        raise ValueError("official eTablón response has no edict list")
    records = [_record_from_row(row, board_url) for row in grid.select("tbody > tr")]
    # The pager switches to links for previous pages after page 1. Determine
    # the current page from the selected page or the displayed record range so
    # those links cannot create a loop back to the beginning.
    current_page = None
    for selected in soup.select(".labelControl strong"):
        if _text(selected).isdigit():
            current_page = int(_text(selected))
    count_text = " ".join(_text(x) for x in soup.select(".labelControl"))
    shown = re.search(r"mostrando del\s+(\d+)\s+al\s+(\d+)", count_text, re.I)
    if current_page is None and shown:
        current_page = (int(shown.group(1)) - 1) // 10 + 1
    current_page = current_page or 1
    links = []
    for anchor in soup.select('a[href*="d-16544-p="]'):
        match = re.search(r"d-16544-p=(\d+)", anchor.get("href", ""))
        if match and int(match.group(1)) > current_page:
            links.append((int(match.group(1)), anchor["href"]))
    next_url = urljoin(board_url, min(links)[1]) if links else None
    total_match = re.search(r"Registros:\s*(\d+)", count_text, re.I)
    return records, next_url, int(total_match.group(1)) if total_match else None


def parse_pbom_inventory(page: str, page_url: str = PBOM_URL) -> list[dict]:
    """Extract the published, named documents from the official PBOM site."""
    soup = BeautifulSoup(page, "html.parser")
    records = {}
    for anchor in soup.select("a[href]"):
        title = _text(anchor)
        href = urljoin(page_url, anchor["href"])
        if not title or not re.search(r"(manual de participaci[oó]n|diagn[oó]stico previo|planos (?:de )?(?:avance|die))", title, re.I):
            continue
        if urlparse(href).scheme not in {"http", "https"}:
            continue
        digest = hashlib.sha256(href.split("?")[0].encode("utf-8")).hexdigest()[:20]
        records.setdefault(digest, {
            "id": f"penaflor-pbom-{digest}",
            "municipio": "Peñaflor",
            "codigo_ine": "41074",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "url": href,
            "inventory_url": page_url,
            "source": "ayuntamiento",
            "origen": "PBOM Peñaflor",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not records:
        raise ValueError("official PBOM inventory contains no recognized planning documents")
    return list(records.values())


class PenaflorAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        current_url = board_url
        seen_urls: set[str] = set()
        records: dict[str, dict] = {}
        clicks = 0
        total: int | None = None
        truncated = False
        max_pages = 100
        while current_url:
            if current_url in seen_urls or clicks >= max_pages:
                truncated = True
                break
            seen_urls.add(current_url)
            try:
                response = session.get(current_url, timeout=40)
                response.raise_for_status()
            except requests.RequestException:
                if records:
                    truncated = True
                    break
                raise
            response.encoding = response.apparent_encoding or "ISO-8859-1"
            try:
                rows, next_url, page_total = parse_board_page(response.text, board_url)
            except Exception:
                if records:
                    truncated = True
                    break
                raise
            if page_total is not None:
                total = page_total
            for record in rows:
                records.setdefault(record["id"], record)
            if next_url and next_url in seen_urls:
                truncated = True
                break
            current_url = next_url
            if current_url:
                clicks += 1
        if total is None and not records:
            raise ValueError("eTablón did not confirm an empty list or return any edicts")
        if total is not None and len(records) < total:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    def _write(self, path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PBOM_URL, timeout=35, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = parse_pbom_inventory(response.text, response.url)
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
