"""Public notice board and current planning document inventory for Rodeiro."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://rodeiro.sedelectronica.gal/board"
PXOM_URL = "https://www.rodeiro.gal/pxom/"
USER_AGENT = "homes-municipio-rodeiro/1.0"
_DATE = re.compile(r"(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](\d{4})(?!\d)")
_PAGE_CAP = 100


def _iso(value: str) -> str | None:
    value = value.strip()
    match = _DATE.search(value)
    try:
        if match:
            day, month, year = (int(part) for part in match.groups())
            return date(year, month, day).isoformat()
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return date.fromisoformat(value).isoformat()
    except ValueError:
        return None
    return None


def parse_board_page(page: str, page_url: str) -> list[dict]:
    """Parse all notice rows from one official ePublico board page."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.AdvertisementBoardListPanel")
    if table is None:
        raise ValueError(f"{page_url}: response has no municipal notice table")
    rows = []
    for row in table.select("tbody tr"):
        cells = {cell.get("class", [""])[0]: cell.get_text(" ", strip=True)
                 for cell in row.select("td[class]")}
        title = cells.get("class_name", "").strip()
        if not title:
            continue
        link = row.select_one("a[href]")
        notice_url = urljoin(page_url, link["href"]) if link else page_url
        parsed_url = urlparse(notice_url)
        if parsed_url.scheme != "https" or parsed_url.hostname != "rodeiro.sedelectronica.gal":
            raise ValueError(f"Unexpected notice URL: {notice_url}")
        doc_id = re.search(r"/preview-document/([^/?#]+)", parsed_url.path)
        identity = doc_id.group(1) if doc_id else "|".join(
            (cells.get("class_folderCode", ""), title, cells.get("class_dateFrom", ""))
        )
        rec = {
            "id": "rodeiro-epublico-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
            "fuente": "rodeiro_sede_electronica",
            "sede": "rodeiro.sedelectronica.gal",
            "documento_id": doc_id.group(1) if doc_id else None,
            "url": notice_url,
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
        published = _iso(cells.get("class_dateFrom", ""))
        if published:
            rec["fecha_publicacion"] = published
        rows.append(rec)
    return rows


def _next_page(soup: BeautifulSoup, current_url: str) -> str | None:
    """Find explicit next-page controls without treating filters as pagination."""
    for link in soup.select("a[href]"):
        label = " ".join((link.get_text(" ", strip=True), link.get("aria-label", ""),
                          link.get("title", ""))).strip().lower()
        classes = " ".join(link.get("class", [])).lower()
        if link.get("rel") == ["next"] or any(word in label for word in ("next", "seguinte", "siguiente", "próxima", "proxima")) or "next" in classes:
            target = urljoin(current_url, link["href"])
            parsed = urlparse(target)
            if parsed.hostname == "rodeiro.sedelectronica.gal" and target != current_url:
                return target
    return None


def read_board(board_url: str, *, session=None, max_pages: int = _PAGE_CAP,
               timeout: float = 30) -> BoardResult:
    """Read the public board and follow every exposed next-page link."""
    parsed = urlparse(board_url)
    if parsed.scheme != "https" or parsed.hostname != "rodeiro.sedelectronica.gal":
        raise ValueError(f"Untrusted municipal board URL: {board_url}")
    client = session or requests.Session()
    visited: set[str] = set()
    records: dict[str, dict] = {}
    current = board_url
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
        response = client.get(current, timeout=timeout, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        page_rows = parse_board_page(response.text, response.url)
        pages += 1
        for record in page_rows:
            records.setdefault(record["id"], record)
        nxt = _next_page(soup, response.url)
        if nxt in visited:
            truncated = True
            break
        current = nxt
    return BoardResult(board_url=board_url, anuncios=list(records.values()),
                       clicks=max(0, pages - 1), truncated=truncated)


def parse_projects(page: str) -> list[dict]:
    """Represent the municipality's published current PXOM and source page."""
    soup = BeautifulSoup(page, "html.parser")
    text = soup.get_text(" ", strip=True).lower()
    if "pxom" not in text or "solo urbano" not in text:
        raise ValueError("The official PXOM page no longer identifies the municipal plan")
    docs = []
    for anchor in soup.select("a[href]"):
        target = urljoin(PXOM_URL, anchor["href"])
        if urlparse(target).hostname == "www.rodeiro.gal" and urlparse(target).path.lower().endswith(".pdf"):
            docs.append({"titulo": anchor.get_text(" ", strip=True) or Path(urlparse(target).path).name,
                         "url": target})
    identity = "rodeiro-pxom-current"
    return [{
        "id": "rodeiro-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
        "municipio": "Rodeiro", "codigo_ine": "36047",
        "titulo": "Plan Xeral de Ordenación Municipal de Rodeiro (PXOM)",
        "tipo": "planeamiento_urbanistico", "fecha": None, "fecha_publicacion": None,
        "url": PXOM_URL, "documentos": docs,
        "source": "ayuntamiento", "origen": "inventario_pxom_municipal",
        "publication_ready": False, "geometry_status": "No se verificó geometría asociada a expedientes de desarrollo",
    }]


class RodeiroAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PXOM_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "www.rodeiro.gal":
            raise ValueError("Unexpected redirect while reading official PXOM page")
        rows = parse_projects(response.text)
        return {**self._write(out_jsonl, rows), "source": PXOM_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {**self._write(out_jsonl, []), "reason": "No public complete register of granted licences was verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
