"""Official planning record reader for Campillo de Arenas.

Public notices are read by the shared Gestiona reader. The separate project
inventory is the Junta de Andalucía's environmental planning record for the
municipal PBOM (DAEPu record 46020).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


SETTINGS = {
    "slug": "campillo-de-arenas",
    "nombre": "Campillo de Arenas",
    "ine": "23019",
    "province": "Jaén",
    "region": "andalucia",
    "planning_url": "https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/46020",
}


def parse_planning_record(page: str, url: str = SETTINGS["planning_url"]) -> list[dict]:
    """Parse the single official PBOM record and its published assessment file."""
    if urlparse(url).hostname != "www.juntadeandalucia.es":
        raise ValueError("Unexpected DAEPu planning source host")
    soup = BeautifulSoup(page, "html.parser")
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    title_match = re.search(r"PLAN BÁSICO DE ORDENACIÓN MUNICIPAL DE CAMPILLO DE ARENAS", text, re.I)
    date_match = re.search(r"Fecha de Resolución:\s*(\d{2}/\d{2}/\d{4})", text, re.I)
    expediente_match = re.search(r"Número de Expediente:\s*\(?\s*([A-Z]{2}/[A-Z]{2}/\d+/\d{4})", text, re.I)
    if not title_match or not date_match or not expediente_match:
        raise ValueError("DAEPu page does not contain the expected Campillo de Arenas PBOM record")
    day, month, year = (int(value) for value in date_match.group(1).split("/"))
    documento = None
    for link in soup.select("a[href]"):
        if link.get_text(" ", strip=True).lower() == "documento":
            target = urljoin(url, link["href"])
            if urlparse(target).hostname == "www.juntadeandalucia.es":
                documento = target
                break
    if not documento:
        raise ValueError("DAEPu PBOM record has no public resolution document")
    record_id = "campillo-de-arenas-daepu-46020"
    return [{
        "id": record_id,
        "municipio": SETTINGS["nombre"],
        "codigo_ine": SETTINGS["ine"],
        "titulo": title_match.group(0),
        "tipo": "planeamiento_urbanistico",
        "fecha_acuerdo": f"{year:04d}-{month:02d}-{day:02d}",
        "expediente": expediente_match.group(1).upper(),
        "url": url,
        "documentos": [{"titulo": "Documento de Alcance del Estudio Ambiental Estratégico (DA)", "url": documento}],
        "source": "Junta de Andalucía",
        "origen": "registro_DAEPu_evaluacion_ambiental_planeamiento",
    }]


class CampilloDeArenasAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal adapter; notice capture delegates to the shared Gestiona reader."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "source": "Junta de Andalucía DAEPu"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(SETTINGS["planning_url"], timeout=30, headers={"User-Agent": "municipal-planning-reader/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != "www.juntadeandalucia.es":
            raise ValueError("Unexpected redirect from official DAEPu source")
        rows = parse_planning_record(response.text, response.url)
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).write_text(json.dumps({"source": SETTINGS["planning_url"], "rows": result["count"]}, indent=2), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No se verificó un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
