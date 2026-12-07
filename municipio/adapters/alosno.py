"""Alosno's official Gestiona notices and municipal PGOU inventory."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://alosno.sedelectronica.es/board/"
PGOU_URL = "https://www.alosno.es/es/areas-tematicas/urbanismo/pgou/"
PGOU_PREFIX = "/export/sites/alosno/es/.galleries/areas-tematicas/Urbanismo/pgou/"


def parse_pgou_inventory(html: str, page_url: str = PGOU_URL) -> list[dict]:
    """Return the published PGOU record and every linked official plan file."""
    soup = BeautifulSoup(html, "html.parser")
    documents = {}
    for anchor in soup.select("a[href]"):
        href = anchor.get("href", "")
        target = urljoin(page_url, href)
        parsed = urlparse(target)
        if (parsed.scheme != "https" or parsed.hostname != "www.alosno.es"
                or not parsed.path.startswith(PGOU_PREFIX) or not parsed.path.lower().endswith(".pdf")):
            continue
        title = " ".join(anchor.get_text(" ", strip=True).split())
        if title:
            documents.setdefault(target, {"titulo": title, "url": target})
    if not documents:
        raise ValueError("Alosno PGOU inventory has no supported official PDF documents")
    agreement = next((doc for doc in documents.values() if "acuerdo de pleno 25-01-2010" in doc["titulo"].lower()), None)
    if agreement is None:
        raise ValueError("Alosno PGOU inventory no longer exposes the plenary agreement")
    identity = "alosno-pgou-" + hashlib.sha256(PGOU_URL.encode()).hexdigest()[:16]
    return [{
        "id": identity,
        "municipio": "Alosno",
        "codigo_ine": "21006",
        "titulo": "Plan General de Ordenación Urbanística de Alosno (PGOU)",
        "tipo": "PGOU",
        "fase": "planeamiento municipal publicado",
        "fecha": None,
        "fecha_acuerdo": "2010-01-25",
        "url": PGOU_URL,
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_municipal",
        "documentos": sorted(documents.values(), key=lambda doc: (doc["titulo"].casefold(), doc["url"])),
        "publication_ready": False,
        "geometry_status": "El inventario documental no publica geometría verificable",
    }]


class AlosnoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://alosno.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
        )

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PGOU_URL, timeout=30, headers={"User-Agent": "homes-municipio-alosno/1.0"}, verify=False)
        response.raise_for_status()
        if urlparse(response.url).hostname != "www.alosno.es":
            raise ValueError("Unexpected redirect while reading Alosno PGOU inventory")
        rows = parse_pgou_inventory(response.text, response.url)
        return {**self._write(Path(out_jsonl), rows), "source": PGOU_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
