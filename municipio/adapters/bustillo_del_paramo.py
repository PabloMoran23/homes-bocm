"""Bustillo del Páramo official municipal notice board and planning page."""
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

PLANNING_URL = "https://www.aytobustillodelparamo.es/ayuntamiento/normativa-municipal/urbanismo/"
BOARD_URL = "https://aytobustillodelparamo.sedelectronica.es/board/"


def parse_planning(html: str, page_url: str = PLANNING_URL) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    if "NORMAS URBANÍSTICAS MUNICIPALES: APROBACIÓN DEFINITIVA" not in text:
        raise ValueError("Municipal definitive planning instrument not found")
    if "12-12-2012" not in text:
        raise ValueError("Explicit definitive publication date missing")
    docs = {}
    for a in soup.select("a[href]"):
        title = a.get_text(" ", strip=True)
        href = urljoin(page_url, a["href"])
        if title in {
            "Normativa Urbanística Municipio de Bustillo del Páramo",
            "Catálogo Definitivo del Municipio",
            "Memoria Vinculante NUM",
        }:
            docs[title] = href
    if "Normativa Urbanística Municipio de Bustillo del Páramo" not in docs:
        raise ValueError("Official municipal planning document link missing")
    canonical = docs["Normativa Urbanística Municipio de Bustillo del Páramo"]
    identity = "bustillo-del-paramo|24026|" + canonical
    rid = "bustillo-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
    return [{
        "id": rid,
        "municipio": "Bustillo del Páramo",
        "codigo_ine": "24026",
        "provincia": "León",
        "tipo": "Normas Urbanísticas Municipales",
        "titulo": "Normas Urbanísticas Municipales de Bustillo del Páramo — aprobación definitiva",
        "fecha_aprobacion": "2012-06-21",
        "fecha_publicacion": "2012-12-12",
        "url": canonical,
        "fuente_url": page_url,
        "documentos": docs,
        "publication_ready": False,
        "geometry_status": "unavailable",
    }]


class BustilloDelParamoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.35)))

    def _planning(self, out_jsonl: Path) -> dict:
        url = str(self.config.get("planning_url") or PLANNING_URL)
        response = requests.get(url, timeout=30, headers={"User-Agent": "homes-municipio-bustillo-del-paramo/1.0"})
        response.raise_for_status()
        rows = parse_planning(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "municipal_current_planning_document"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._planning(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._planning(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
