"""Cantimpalos: official Gestiona board and Castilla y León PLAU archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLAU_HOME = "https://servicios.jcyl.es/PlanPublica/default_plau.do"
PLAU_BASE = "https://servicios.jcyl.es/PlanPublica/"
PLAU_PROVINCE = "https://servicios.jcyl.es/PlanPublica/lmuni_plau.do?provincia=40"
INE = "40041"
MUNICIPALITY_ID = "041"
_DMY = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*$")


def _iso(value: str) -> str | None:
    match = _DMY.match(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_plau_page(source: str) -> list[dict[str, Any]]:
    """Parse one PLAU result page; retain every listed instrument/document."""
    soup = BeautifulSoup(source, "html.parser")
    table = soup.select_one("table.cuadroAplicacion")
    if table is None:
        raise ValueError("PLAU response has no document result table")
    result: list[dict[str, Any]] = []
    for row in table.select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 6:
            continue
        title = cells[4].get_text(" ", strip=True)
        doc_link = cells[5].select_one('a[href*="openDocuIndice.do"]')
        if not title:
            continue
        publication = cells[2].get_text(" ", strip=True)
        agreement = cells[3].get_text(" ", strip=True)
        # A small number of official rows have no hosted file. Their board
        # link still exposes a stable PLAU record key in the onclick handler.
        row_link = row.select_one("a[onclick]")
        identity = re.search(r"cDocId=(\d+)", doc_link.get("href", "")) if doc_link else None
        if identity is None and row_link:
            identity = re.search(r"doGoBoletin\(['\"](\d+)['\"]", row_link.get("onclick", ""))
        doc_id = identity.group(1) if identity else None
        if doc_id is None:
            stable_row = "|".join((cells[0].get_text(" ", strip=True), cells[1].get_text(" ", strip=True), publication, agreement, title))
            doc_id = "row-" + hashlib.sha256((INE + "|" + stable_row).encode("utf-8")).hexdigest()[:16]
        detail_url = urljoin(PLAU_BASE, doc_link["href"]) if doc_link else PLAU_PROVINCE
        result.append({
            "id": f"cantimpalos-plau-{doc_id}",
            "municipio": "Cantimpalos",
            "codigo_ine": INE,
            "titulo": title,
            "tipo": "documento de planeamiento urbanístico",
            "libro": cells[0].get_text(" ", strip=True),
            "instrumento": cells[1].get_text(" ", strip=True),
            "fecha_publicacion": _iso(publication),
            "fecha_acuerdo": _iso(agreement),
            "url": detail_url,
            "source_url": PLAU_HOME,
            "source": "ayuntamiento",
            "origen": "archivo_planeamiento_jcyl",
            "documento_id": identity.group(1) if identity else None,
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    return result


class CantimpalosAyuntamientoAdapter(AyuntamientoAdapter):
    BOARD = "https://cantimpalos.sedelectronica.es/board/"

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://cantimpalos.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Shared Gestiona reader follows every Wicket "Mostrar más" page and
        # preserves source metadata and globally unique source/document IDs.
        return read_board(board_url)

    @staticmethod
    def _fetch_plau() -> list[dict[str, Any]]:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-cantimpalos/1.0"}
        home = session.get(PLAU_HOME, headers=headers, timeout=30)
        home.raise_for_status()
        soup = BeautifulSoup(home.text, "html.parser")
        province_link = next(
            (a for a in soup.select("a[href]") if a.get_text(" ", strip=True) == "Segovia"),
            None,
        )
        if province_link is None:
            raise ValueError("PLAU no longer exposes the Segovia municipality list")
        province = session.get(urljoin(PLAU_HOME, province_link["href"]), headers=headers, timeout=30)
        province.raise_for_status()
        soup = BeautifulSoup(province.text, "html.parser")
        form = soup.find("form", action=re.compile("searchVPubDocMuniPlau"))
        if form is None or soup.select_one('#municipio option[value="041"]') is None:
            raise ValueError("PLAU no longer exposes Cantimpalos in the Segovia list")
        action = urljoin(PLAU_HOME, form.get("action", ""))
        payload = {
            "bInfoPublica": "N",
            "pager.sortname": "fPublicacion",
            "pager.sortindex": "-3",
            "provincia": "40",
            "municipio": MUNICIPALITY_ID,
            "filtroSelDoc": "TODOS",
            "bIncluirHist": "S",
            "pager.size": "15",
            "pager.offset": "0",
            "urlResults": "searchVPubDocMuniPlau.do",
        }
        rows: dict[str, dict[str, Any]] = {}
        offset = 0
        while True:
            payload["pager.offset"] = str(offset)
            response = session.post(action, data=payload, headers=headers, timeout=30)
            response.raise_for_status()
            page_rows = parse_plau_page(response.text)
            if not page_rows:
                if offset == 0:
                    raise ValueError("PLAU returned no Cantimpalos planning documents")
                break
            previous = len(rows)
            for record in page_rows:
                rows.setdefault(record["id"], record)
            if len(rows) == previous or len(page_rows) < 15:
                break
            offset += 15
            if offset > 300:
                raise ValueError("PLAU pagination exceeded reviewed safety bound")
        if not rows:
            raise ValueError("PLAU returned an empty planning archive")
        return list(rows.values())

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": "PLAU Castilla y León"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._fetch_plau())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
