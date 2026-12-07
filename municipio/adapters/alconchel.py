"""Verified official planning inventory for Alconchel.

The municipal notice board uses the shared Gestiona reader configured in the
manifest. This adapter supplies the separate, verified SITEX planning record.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

SITEX_URL = "https://sitex.juntaex.es/SITEX/planeamiento"
SITEX_RESULTS_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/listadoresultadossigcat"
_DETAIL_ID = re.compile(r"viewsigcat/(\d+)")
_DATE = re.compile(r"(\d{2})/(\d{2})/(\d{4})")


def parse_inventory(html: str) -> list[dict[str, Any]]:
    """Parse the municipality-specific SITEX result tree without filtering status."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for anchor in soup.select('a[onclick*="viewsigcat/"]'):
        onclick = anchor.get("onclick") or ""
        match = _DETAIL_ID.search(onclick)
        title = anchor.get("title", "").strip()
        if not match or not title:
            continue
        record_id = match.group(1)
        status_text = anchor.get_text(" ", strip=True)
        status_match = re.search(r"-\s*(V|NV|TR)\s*$", status_text)
        date_match = _DATE.search(title)
        row: dict[str, Any] = {
            "id": f"alconchel-sitex-{record_id}",
            "municipio": "Alconchel",
            "codigo_ine": "06007",
            "titulo": title,
            "tipo": "planeamiento urbanístico o territorial",
            "url": f"https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/{record_id}",
            "source": "Junta de Extremadura - SITEX",
            "origen": "inventario_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        if status_match:
            row["estado"] = {"V": "Vigente", "NV": "No vigente", "TR": "En tramitación"}[status_match.group(1)]
        if date_match:
            day, month, year = (int(value) for value in date_match.groups())
            row["fecha_publicacion_definitiva"] = f"{year:04d}-{month:02d}-{day:02d}"
        rows.append(row)
    return rows


class AlconchelAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for SITEX planning inventory; notices use shared Gestiona."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-alconchel/1.0"}
        response = session.get(SITEX_URL, timeout=30, headers=headers)
        response.raise_for_status()
        if "id=\"PtofiguraMunicipio\"" not in response.text or "option value='8'>Alconchel" not in response.text:
            raise ValueError("SITEX no presenta el selector oficial de municipios esperado")
        results = session.post(
            SITEX_RESULTS_URL,
            data={"municipioseleccionado": "8"},
            headers={**headers, "X-Update": "planeamientosindex"},
            timeout=30,
        )
        results.raise_for_status()
        rows = parse_inventory(results.text)
        if not rows:
            raise ValueError("SITEX no devolvió registros de planeamiento para Alconchel")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "official_municipal_planning_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
