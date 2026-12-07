"""Majadas official notice board and current SITEX planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

BOARD_URL = "https://majadas.sedelectronica.es/board/"
SITEX_REGISTER = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
SITEX_BASE = "https://sitex.juntaex.es"
USER_AGENT = "homes-municipio-majadas/1.0"


def parse_planning_register(document: str) -> list[dict]:
    """Return current SITEX instruments affecting Majadas from its register."""
    soup = BeautifulSoup(document, "html.parser")
    records: dict[str, dict] = {}
    for row in soup.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.select("th, td")]
        if not cells or not any(re.search(r"\bMajadas\b", cell, re.I) for cell in cells):
            continue
        link = row.select_one('a[href*="ptofigura="]')
        if not link:
            continue
        detail_url = urljoin(SITEX_BASE, link["href"])
        if urlparse(detail_url).hostname != "sitex.juntaex.es":
            continue
        # SITEX register columns: registry number, registration date, reference,
        # municipality, state, detail link. Keep only instruments marked current.
        state = next((cell for cell in cells if cell.lower() in {"vigente", "no vigente", "en trámite"}), "")
        if state.lower() != "vigente":
            continue
        registry = cells[0] if cells else ""
        ref = cells[2] if len(cells) > 2 else ""
        municipality = next((cell for cell in cells if re.search(r"\bMajadas\b", cell, re.I)), "Majadas")
        title = ref or "Instrumento de planeamiento"
        stable = hashlib.sha256(f"{detail_url}|{registry}".encode()).hexdigest()[:20]
        records[detail_url] = {
            "id": f"majadas-sitex-{stable}",
            "municipio": "Majadas",
            "codigo_ine": "10114",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "estado": state,
            "referencia": ref or None,
            "expediente": registry or None,
            "fecha_registro": _iso_date(cells[1]) if len(cells) > 1 else None,
            "municipios": municipality,
            "url": detail_url,
            "inventory_url": SITEX_REGISTER,
            "source": "SITEX - Junta de Extremadura",
            "origen": "registro_instrumentos_planeamiento_vigentes",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
    return list(records.values())


def _iso_date(value: str) -> str | None:
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", value.strip())
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


class MajadasAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter required by the municipal registry; notices use shared Gestiona reader."""

    def backfill_proyectos(self, out_jsonl: Path):
        response = requests.get(SITEX_REGISTER, timeout=40, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "sitex.juntaex.es":
            raise ValueError("Unexpected SITEX redirect")
        rows = parse_planning_register(response.text)
        if not rows:
            raise ValueError("SITEX register returned no current Majadas planning instruments")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {
            "count": len(rows),
            "written": len(rows),
            "publication_ready": False,
            "coverage": "vigent_sitex_register_instruments",
            "source_url": SITEX_REGISTER,
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
