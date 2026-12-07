"""Official Riotuerto planning inventory and municipal records adapter."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = (
    "https://riotuerto.sedelectronica.es/transparency/"
    "d2c44d7a-b4af-4809-b83b-f4a57e00d393/"
)
OFFICIAL_HOST = "riotuerto.sedelectronica.es"


def parse_planning_inventory(page: str, page_url: str = PLANNING_URL) -> list[dict]:
    """Parse all linked items from the municipality's planeamiento page."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    for link in soup.select("a[href]"):
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.hostname != OFFICIAL_HOST:
            continue
        if "/preview-document/" not in parsed.path:
            continue
        title = link.get_text(" ", strip=True)
        if not title:
            continue
        document_id = parsed.path.rstrip("/").rsplit("/", 1)[-1]
        key = "riotuerto-plan-" + hashlib.sha256(document_id.encode()).hexdigest()[:20]
        records.setdefault(key, {
            "id": key,
            "municipio": "Riotuerto",
            "codigo_ine": "39064",
            "titulo": title,
            "tipo": "documento_planeamiento_urbanistico",
            "url": page_url,
            "url_documento": target,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_transparencia",
            "publication_ready": False,
            "geometry_status": "No se publica geometría en el inventario.",
        })
    if not records:
        raise ValueError("El inventario oficial ya no expone documentos de planeamiento")
    return list(records.values())


class RiotuertoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://aytoriotuerto.es")

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": "homes-municipio-riotuerto/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != OFFICIAL_HOST:
            raise ValueError("El inventario de planeamiento redirigió fuera de la sede oficial")
        rows = parse_planning_inventory(response.text, response.url)
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
