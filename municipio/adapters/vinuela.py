"""Official Viñuela planning record; announcements use shared Gestiona reader."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_RECORD = "https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/51380"


def parse_planning_record(page: str, url: str = PLANNING_RECORD) -> list[dict[str, Any]]:
    """Parse the published Junta EAE record, rejecting changed/other records."""
    soup = BeautifulSoup(page, "html.parser")
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    title_match = re.search(r"Actuación:\s*(.*?)\s+Provincia:", text, re.I)
    date_match = re.search(r"Fecha de Resolución:\s*(\d{2}/\d{2}/\d{4})", text, re.I)
    case_match = re.search(r"Número de Expediente:\s*(EA/MA/16/25)", text, re.I)
    if not title_match or not date_match or not case_match:
        raise ValueError("Junta planning record no longer exposes the verified Viñuela PBOM fields")
    title = title_match.group(1).strip()
    if "VIÑUELA" not in title.upper() or "PLAN BÁSICO DE ORDENACIÓN MUNICIPAL" not in title.upper():
        raise ValueError("Unexpected planning record at configured Junta URL")
    day, month, year = date_match.group(1).split("/")
    resolution_date = f"{year}-{month}-{day}"
    attachment = next((a for a in soup.select("a[href]")
                       if "documento" in a.get_text(" ", strip=True).lower()), None)
    documents = []
    if attachment:
        documents.append({
            "titulo": attachment.get_text(" ", strip=True),
            "url": urljoin(url, attachment["href"]),
        })
    case = case_match.group(1).upper()
    return [{
        "id": "vinuela-proy-" + hashlib.sha256(case.encode()).hexdigest()[:16],
        "municipio": "Viñuela",
        "codigo_ine": "29099",
        "titulo": title,
        "tipo": "Admisión/ Inadmisión Trámite",
        "fecha": None,
        "fecha_resolucion": resolution_date,
        "url": url,
        "url_documento": documents[0]["url"] if documents else None,
        "documentos": documents,
        "source": "Junta de Andalucía",
        "origen": "registro_resoluciones_evaluacion_ambiental_planeamiento",
        "expediente": case,
        "publication_ready": False,
        "geometry_status": "No se publica geometría en el registro consultado",
    }]


class VinuelaAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the verified Junta planning record; Gestiona handles notices."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_RECORD, timeout=30, headers={
            "User-Agent": self.config.get("user_agent", "homes-municipio-vinuela/1.0")
        })
        response.raise_for_status()
        if response.url.split(";")[0] != PLANNING_RECORD:
            raise ValueError("Unexpected redirect from Junta planning record")
        rows = parse_planning_record(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_RECORD,
                "publication_ready": False, "coverage": "verified_environmental_planning_record"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def _empty(self, path: Path, reason: str) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "count": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public municipal licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

