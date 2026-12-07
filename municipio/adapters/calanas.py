"""Verified planning record from Calañas's official transparency portal."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PLANNING_URL = (
    "https://calanas.sedelectronica.es/transparency/"
    "af18cbe4-1a66-4c03-8ac3-848148f08d17/"
)
ALLOWED_HOST = "calanas.sedelectronica.es"
DOCUMENT_PATH = re.compile(r"^/preview-document/[0-9a-f-]{36}$", re.I)


def parse_planning_page(page: str, source_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Return the official PGOU record and its linked documents.

    The portal page is a single record, grouped under the PGOU category. Dates
    are not supplied consistently on that page, so none are inferred here.
    """
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    if "PLAN GENERAL DE ORDENACIÓN URBANÍSTICA" not in text.upper():
        raise ValueError("Calañas transparency page no longer exposes the PGOU record")

    documents: dict[str, dict[str, str]] = {}
    for anchor in soup.select('a[href]'):
        target = urljoin(source_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.hostname != ALLOWED_HOST or not DOCUMENT_PATH.fullmatch(parsed.path):
            continue
        title = anchor.get_text(" ", strip=True)
        if title:
            documents.setdefault(target, {"titulo": title, "url": target})

    if not documents:
        raise ValueError("Calañas PGOU page no longer exposes public source documents")

    record_id = "calanas-proy-pgou-" + hashlib.sha256(source_url.encode()).hexdigest()[:16]
    return [{
        "id": record_id,
        "municipio": "Calañas",
        "codigo_ine": "21017",
        "titulo": "Plan General de Ordenación Urbanística de Calañas (PGOU)",
        "tipo": "planeamiento_urbanistico",
        "url": source_url,
        "source": "ayuntamiento",
        "origen": "portal_transparencia_planeamiento",
        "documentos": list(documents.values()),
        "fecha": None,
        "fecha_publicacion": None,
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se publica geometría georreferenciada en el inventario capturado",
    }]


class CalanasAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(
            PLANNING_URL,
            timeout=30,
            headers={"User-Agent": "homes-municipio-calanas/1.0"},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != ALLOWED_HOST:
            raise ValueError("Unexpected redirect while reading Calañas planning portal")
        rows = parse_planning_page(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {
            "status": "ok",
            "rows": len(rows),
            "source": PLANNING_URL,
            "publication_ready": False,
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "Licencias disabled for this municipality"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
