"""Public planning inventory for Algar; no dates or geometry are inferred."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANEAMIENTO_URL = "https://www.dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/algar/"
PBOM_URL = PLANEAMIENTO_URL + "pbom/index.html"
USER_AGENT = "homes-municipio-algar/1.0"


def parse_planning_pages(planeamiento_html: str, pbom_html: str) -> list[dict]:
    """Return the currently published planning instrument and named PBOM project."""
    records: dict[str, dict] = {}
    planning = BeautifulSoup(planeamiento_html, "html.parser").get_text(" ", strip=True)
    if "Normas Subsidiarias de Planeamiento" in planning and "1995" in planning:
        title = "Normas Subsidiarias de Planeamiento de Algar (1995)"
        url = PLANEAMIENTO_URL
        key = "algar-plan-" + hashlib.sha256(url.encode()).hexdigest()[:16]
        records[key] = {
            "id": key, "municipio": "Algar", "codigo_ine": "11003",
            "titulo": title, "tipo": "planeamiento urbanístico vigente",
            "url": url, "inventory_url": PLANEAMIENTO_URL,
            "source": "diputacion_de_cadiz", "origen": "planeamiento_vigente",
            "publication_ready": False, "geometry_status": "unavailable",
        }

    soup = BeautifulSoup(pbom_html, "html.parser")
    text = soup.get_text(" ", strip=True)
    if "PBOM de ALGAR" in text:
        title = "Plan Básico de Ordenación Municipal (PBOM) de Algar"
        phase = "Fase 1: actos preparatorios" if "FASE 1: ACTOS PREPARATORIOS" in text else None
        key = "algar-plan-" + hashlib.sha256(PBOM_URL.encode()).hexdigest()[:16]
        record = {
            "id": key, "municipio": "Algar", "codigo_ine": "11003",
            "titulo": title, "tipo": "instrumento de planeamiento en tramitación",
            "url": PBOM_URL, "inventory_url": PBOM_URL,
            "source": "diputacion_de_cadiz", "origen": "pbom",
            "publication_ready": False, "geometry_status": "unavailable",
        }
        if phase:
            record["fase"] = phase
        records[key] = record
    if not records:
        raise ValueError("No se encontraron referencias oficiales de planeamiento de Algar")
    return list(records.values())


class AlgarAyuntamientoAdapter(AyuntamientoAdapter):
    def _planning_records(self) -> list[dict]:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        pages = []
        for url in (PLANEAMIENTO_URL, PBOM_URL):
            response = session.get(url, timeout=35)
            response.raise_for_status()
            if response.url.split("/")[2] != "www.dipucadiz.es":
                raise ValueError(f"Redirección inesperada en fuente de planeamiento: {response.url}")
            pages.append(response.text)
        return parse_planning_pages(*pages)

    def backfill_proyectos(self, out_jsonl: Path):
        rows = self._planning_records()
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "official_current_planning_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
