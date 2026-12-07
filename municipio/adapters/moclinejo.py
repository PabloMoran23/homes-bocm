"""Moclinejo's public notice mirror and official urban-planning publication."""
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


BOARD_URL = "https://sede.malaga.es/moclinejo/tablon-de-anuncios/"
PLANNING_URL = "https://www.juntadeandalucia.es/boja/2009/76/54"
USER_AGENT = "homes-municipio-moclinejo/1.0"
MAX_BOARD_PAGES = 100
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso_date(value: str) -> str | None:
    match = _DMY.fullmatch(value.strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_notice_page(page: str, page_url: str) -> tuple[list[dict], list[str]]:
    """Parse all rows in the municipal board and any explicit next-page link."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict] = []
    table = soup.select_one("table.card-list-table")
    if table is None:
        raise ValueError(f"Municipal notice table not found at {page_url}")

    for row in table.select("tr"):
        if row.find("th"):
            continue
        cells = row.find_all("td", recursive=False)
        if len(cells) < 4:
            continue
        values = [cell.get_text(" ", strip=True) for cell in cells]
        date_text, title, unit, description = values[:4]
        title = re.sub(r"^TÍTULO:\s*", "", title, flags=re.I).strip()
        date_text = re.sub(r"^FECHA:\s*", "", date_text, flags=re.I).strip()
        unit = re.sub(r"^UNIDAD TRAMITADORA:\s*", "", unit, flags=re.I).strip()
        description = re.sub(r"^DESCRIPCIÓN:\s*", "", description, flags=re.I).strip()
        form = row.select_one("form[id^=form_]")
        document_id = form.select_one("input[name=ID]").get("value", "") if form else ""
        stable_key = document_id or "|".join((date_text, title, description))
        record_id = "moclinejo-mirror-" + hashlib.sha256(stable_key.encode("utf-8")).hexdigest()[:20]
        record = {
            "id": record_id,
            "fuente": "tablon_municipal",
            "documento_id": document_id or None,
            "titulo": title,
            "url": page_url,
            "source_url": page_url,
            "fecha_publicacion": _iso_date(date_text),
            "descripcion": description,
        }
        if unit:
            record["unidad_tramitadora"] = unit
        if title:
            records.append(record)

    next_urls: list[str] = []
    for anchor in soup.select('a[rel="next"][href], .pagination a[href], nav.pagination a[href]'):
        target = urljoin(page_url, anchor["href"])
        if urlparse(target).netloc == urlparse(BOARD_URL).netloc and target not in next_urls:
            next_urls.append(target)
    return records, next_urls


def parse_planning_page(page: str) -> list[dict]:
    """Create a project record only when the official BOJA page names the instrument."""
    text = BeautifulSoup(page, "html.parser").get_text(" ", strip=True)
    if "proyecto de delimitación de suelo urbano" not in text.lower():
        raise ValueError("The BOJA page does not confirm Moclinejo's urban delimitation")
    record_id = "moclinejo-planeamiento-boja-2009-76-54"
    return [{
        "id": record_id,
        "municipio": "Moclinejo",
        "codigo_ine": "29071",
        "titulo": "Proyecto de Delimitación de Suelo Urbano de Moclinejo",
        "tipo": "Delimitación de Suelo Urbano",
        "fecha_publicacion": "2009-04-22",
        "url": PLANNING_URL,
        "source": "Junta de Andalucía, BOJA",
        "origen": "planeamiento_oficial",
        "publication_ready": False,
        "geometry_status": "unavailable",
    }]


class MoclinejoAyuntamientoAdapter(AyuntamientoAdapter):
    slug = "moclinejo"
    base_url = "https://sede.malaga.es/moclinejo"

    def __init__(self, slug: str = "moclinejo", config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or self.base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def read_anuncios(self, board_url: str) -> BoardResult:
        queue = [board_url]
        seen_pages: set[str] = set()
        seen_ids: set[str] = set()
        records: list[dict] = []
        truncated = False
        while queue and len(seen_pages) < MAX_BOARD_PAGES:
            current = queue.pop(0)
            if current in seen_pages:
                truncated = True
                break
            seen_pages.add(current)
            if urlparse(current).netloc != urlparse(BOARD_URL).netloc:
                truncated = True
                break
            try:
                response = self.session.get(current, timeout=30)
                response.raise_for_status()
                page_records, next_urls = parse_notice_page(response.text, response.url)
            except (requests.RequestException, ValueError):
                truncated = True
                break
            for record in page_records:
                if record["id"] not in seen_ids:
                    records.append(record)
                    seen_ids.add(record["id"])
            if any(target in seen_pages for target in next_urls):
                truncated = True
                break
            queue.extend(target for target in next_urls if target not in queue)
        if queue:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=records, clicks=max(0, len(seen_pages) - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = self.session.get(PLANNING_URL, timeout=30)
        response.raise_for_status()
        rows = parse_planning_page(response.text)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "official_planning_publication"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
