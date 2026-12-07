"""Turégano municipal board and official Castilla y León planning archive."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = (
    "https://servicios.jcyl.es/PlanPublica/"
    "searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=40&municipio=208&bIncluirHist=S"
)
PLANNING_HOST = "servicios.jcyl.es"
PLANNING_ROOT = "https://servicios.jcyl.es/PlanPublica/"
BOARD_URL = "https://turegano.sedelectronica.es/board/"
USER_AGENT = "homes-municipio-turegano/1.0"


def _iso_date(value: str) -> str | None:
    value = value.strip()
    if not value:
        return None
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_planning_inventory(document: str, source_url: str = PLANNING_URL) -> list[dict]:
    """Parse all rows in the official municipal PLAU register without filtering."""
    if urlparse(source_url).hostname != PLANNING_HOST:
        raise ValueError("Unexpected planning inventory host")
    soup = BeautifulSoup(document, "html.parser")
    records: dict[str, dict] = {}
    for row in soup.select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 5:
            continue
        instrument_group = cells[0].get_text(" ", strip=True)
        instrument = cells[1].get_text(" ", strip=True)
        publication = cells[2].get_text(" ", strip=True)
        agreement = cells[3].get_text(" ", strip=True)
        title = cells[4].get_text(" ", strip=True)
        if not title:
            continue

        # PLAU includes the stable cDocId in its official document index links.
        document_id = None
        for link in cells[-1].select("a[href]"):
            match = re.search(r"[?&]cDocId=(\d+)", link["href"])
            if match:
                document_id = match.group(1)
                break
        if not document_id:
            # Some records have no index link; their official BOCYL publication
            # key is exposed in the onclick handler on the publication date.
            onclick = cells[2].find("a")
            match = re.search(r"doGoBoletin\('(\d+)'", onclick.get("onclick", "")) if onclick else None
            if match:
                document_id = match.group(1)
        if not document_id:
            raise ValueError(f"PLAU row has no stable document ID: {title}")

        file_url = f"{PLANNING_ROOT}ldoc_files.do?cDocId={document_id}"
        index_url = f"{PLANNING_ROOT}openDocuIndice.do?cDocId={document_id}"
        record = {
            "id": f"turegano-plau-{document_id}",
            "municipio": "Turégano",
            "codigo_ine": "40208",
            "titulo": title,
            "tipo": "planeamiento_urbanistico" if instrument_group == "PU" else "ordenacion_territorial",
            "instrumento": instrument,
            "categoria_original": instrument_group,
            "fecha_publicacion": _iso_date(publication),
            "fecha_acuerdo": _iso_date(agreement),
            "expediente": None,
            "url": index_url,
            "adjuntos_url": file_url,
            "source": "ayuntamiento",
            "origen": "archivo_planeamiento_jcyl",
            "inventory_url": source_url,
        }
        records.setdefault(document_id, record)
    if not records:
        raise ValueError("No planning records found in official PLAU inventory")
    return list(records.values())


def _next_planning_offset(document: str, current_offset: int) -> int | None:
    soup = BeautifulSoup(document, "html.parser")
    offsets = []
    for link in soup.select("a.rnavLink[onclick]"):
        match = re.search(r"pager\.offset(?:=|%26pager\.offset=)(\d+)", link["onclick"])
        if match and int(match.group(1)) > current_offset:
            offsets.append(int(match.group(1)))
    return min(offsets) if offsets else None


class TureganoAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for all Gestiona notices and the complete PLAU municipality list."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {"count": len(rows), "written": len(rows), "status": "ok"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        session = requests.Session()
        headers = {"User-Agent": USER_AGENT}
        response = session.get(PLANNING_URL, timeout=40, headers=headers)
        response.raise_for_status()
        if urlparse(response.url).hostname != PLANNING_HOST:
            raise ValueError("Unexpected redirect from official PLAU inventory")
        rows_by_id: dict[str, dict] = {}
        page = response
        offset = 0
        seen_offsets: set[int] = set()
        while True:
            if offset in seen_offsets:
                raise ValueError("Repeated PLAU pagination offset")
            seen_offsets.add(offset)
            for record in parse_planning_inventory(page.text, page.url):
                rows_by_id.setdefault(record["id"], record)
            next_offset = _next_planning_offset(page.text, offset)
            if next_offset is None:
                break
            offset = next_offset
            page_url = (
                "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
                f"?pager.size=15&pager.reload=no&municipio=208&provincia=40"
                f"&bInfoPublica=N&bIncluirHist=S&urlResults=searchVPubDocMuniPlau.do"
                f"&pager.offset={offset}"
            )
            page = session.get(page_url, timeout=40, headers=headers)
            page.raise_for_status()
            if urlparse(page.url).hostname != PLANNING_HOST:
                raise ValueError("Unexpected redirect from PLAU results page")
        return self._write(out_jsonl, list(rows_by_id.values()))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        result = self._write(out_jsonl, [])
        result.update({"disabled": True, "reason": "No verified public licence register"})
        return result

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
