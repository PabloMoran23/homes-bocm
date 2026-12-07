"""Fermoselle Gestiona notices and official Castilla y León planning archive."""
from __future__ import annotations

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

PLAU_BASE = "https://servicios.jcyl.es/PlanPublica/"
PLAU_MUNICIPALITY = "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=49&municipio=065"
USER_AGENT = "homes-municipio-fermoselle/1.0"


def _iso_date(value: str) -> str | None:
    value = " ".join(value.split())
    for fmt in ("%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_plau(html: str, page_url: str = PLAU_MUNICIPALITY) -> list[dict[str, Any]]:
    """Parse all municipal records shown by the official PLAU results page."""
    soup = BeautifulSoup(html, "html.parser")
    table = next((t for t in soup.select("table") if t.select_one("tr td")), None)
    if table is None:
        raise ValueError("PLAU results table not found")
    rows: dict[str, dict[str, Any]] = {}
    found = False
    for tr in table.select("tr"):
        cells = [" ".join(td.get_text(" ", strip=True).split()) for td in tr.find_all("td", recursive=False)]
        if len(cells) < 5 or cells[0] not in {"PU", "GU", "OT", "CU", "EU", "SU", "UE"}:
            continue
        link = next((a for a in tr.select("a[onclick]") if "doGoBoletin" in a.get("onclick", "")), None)
        onclick = link.get("onclick", "") if link else ""
        match = re.search(r"doGoBoletin\(['\"](\d+)['\"],\s*['\"]([^'\"]+)['\"]", onclick)
        if not match:
            continue
        doc_id, official_key = match.groups()
        if not official_key.startswith("49065-"):
            continue
        found = True
        files = []
        for a in tr.select("a[href]"):
            href = urljoin(page_url, a["href"])
            if "cDocId=" in href and ("openDocuIndice.do" in href or "ldoc_files.do" in href):
                files.append({"titulo": a.get_text(" ", strip=True) or "Documentación del expediente", "url": href})
        publication = _iso_date(cells[2])
        approval = _iso_date(cells[3])
        url = urljoin(PLAU_BASE, f"openDocuIndice.do?cDocId={doc_id}")
        key = f"fermoselle-plau-{doc_id}"
        rows.setdefault(key, {
            "id": key,
            "municipio": "Fermoselle",
            "codigo_ine": "49065",
            "titulo": cells[4],
            "tipo": "planeamiento_urbanistico" if cells[0] == "PU" else "actuacion_urbanistica",
            "categoria_original": cells[0],
            "instrumento_original": cells[1],
            "fecha_publicacion": publication,
            "fecha_acuerdo": approval,
            "url": url,
            "inventory_url": page_url,
            "source": "Junta de Castilla y León PLAU",
            "origen": "archivo_planeamiento_municipal",
            "documentos": files,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registro PLAU no vincula geometría del expediente.",
        })
    if not found:
        raise ValueError("PLAU page contains no verifiable Fermoselle records")
    return list(rows.values())


class FermoselleAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://fermoselle.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLAU_MUNICIPALITY, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = parse_plau(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLAU_MUNICIPALITY, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
