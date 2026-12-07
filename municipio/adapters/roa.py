"""Roa municipal adapter: Junta planning inventory and shared Gestiona board."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
PLANNING_HOST = "servicios.jcyl.es"
PAGE_SIZE = 15
DATE_RE = re.compile(r"^\d{2}/\d{2}/\d{4}$")


def _iso(value: str) -> str | None:
    if not DATE_RE.fullmatch(value):
        return None
    day, month, year = (int(part) for part in value.split("/"))
    return f"{year:04d}-{month:02d}-{day:02d}"


def parse_planning_page(source: str, page_url: str) -> list[dict]:
    """Parse one Junta page, preserving its documented dates and document URLs."""
    soup = BeautifulSoup(source, "html.parser")
    table = soup.select_one("table.cuadroAplicacion")
    if table is None:
        raise ValueError("La respuesta de PLAU no contiene el listado municipal")
    records = []
    for row in table.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.select("th, td")]
        if len(cells) < 5 or cells[0] == "Libro":
            continue
        libro, instrumento, publication, agreement, title = cells[:5]
        links = []
        for link in row.select("a[href]"):
            url = urljoin(page_url, link["href"])
            if "/PlanPublica/" in url and "cDocId=" in url:
                # PLAU includes a session ID in link paths; the document ID is
                # the durable public locator and does not need that session.
                links.append(re.sub(r";jsessionid=[^/?]+", "", url))
        document_url = next((u for u in links if "/ldoc_files.do" in u), None)
        if not document_url:
            document_url = next(iter(links), None)
        row_key = next((re.search(r"cDocId=(\d+)", u).group(1) for u in links if re.search(r"cDocId=(\d+)", u)), None)
        if not row_key:
            # The Junta row's publication link contains the official document key.
            onclick = row.select_one("a[onclick]")
            match = re.search(r"doGoBoletin\('([^']+)'", onclick.get("onclick", "") if onclick else "")
            row_key = match.group(1) if match else None
        if not row_key:
            row_key = hashlib.sha256(f"{libro}|{instrumento}|{publication}|{title}".encode()).hexdigest()[:20]
        records.append({
            "id": f"jcyl-plau-roa-{row_key}",
            "municipio": "Roa",
            "codigo_ine": "09321",
            "titulo": title,
            "tipo": f"{libro} / {instrumento}",
            "fecha_publicacion": _iso(publication),
            "fecha_acuerdo": _iso(agreement),
            "url": document_url or page_url,
            "inventory_url": page_url,
            "source": "Junta de Castilla y León - PLAU",
            "origen": "inventario_planeamiento_oficial",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    return records


class RoaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipality's verified planning catalogue."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Kept for callers that explicitly choose this reader; the manifest uses
        # the shared Gestiona reader so its session and paging logic stay common.
        return read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-roa/1.0"})
        rows: dict[str, dict] = {}
        offset = 0
        visited: set[int] = set()
        while offset not in visited:
            visited.add(offset)
            params = {
                "pager.size": PAGE_SIZE,
                "pager.reload": "no",
                "municipio": "321",
                "provincia": "09",
                "bInfoPublica": "N",
                "urlResults": "searchVPubDocMuniPlau.do",
                "pager.offset": offset,
                "pager.sortindex": "-3",
                "pager.sortname": "fPublicacion",
            }
            response = session.get(PLANNING_URL, params=params, timeout=30)
            response.raise_for_status()
            if response.url.split("/", 3)[2] != PLANNING_HOST:
                raise ValueError("Redirección inesperada del inventario PLAU")
            page_rows = parse_planning_page(response.text, response.url)
            if not page_rows:
                break
            for record in page_rows:
                rows.setdefault(record["id"], record)
            if len(page_rows) < PAGE_SIZE:
                break
            offset += PAGE_SIZE
        else:
            raise ValueError("Bucle detectado en paginación de PLAU")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows.values()),
            encoding="utf-8",
        )
        return {
            "count": len(rows),
            "written": len(rows),
            "publication_ready": False,
            "coverage": "all_pages_of_municipal_planning_inventory",
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público de licencias"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
