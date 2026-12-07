"""Official Meruelo planning inventory and shared Gestiona notice board."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PGOU_URL = "https://meruelo.es/ayuntamiento/plan-general-de-ordenacion-urbana/"
MUNICIPAL_HOST = "meruelo.es"


def parse_planning_inventory(document: str, page_url: str = PGOU_URL) -> list[dict]:
    """Return official planning documents exposed by the municipal PGOU page."""
    soup = BeautifulSoup(document, "html.parser")
    records: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.hostname != MUNICIPAL_HOST:
            continue
        if not parsed.path.lower().endswith(".pdf"):
            continue
        key = "meruelo-plan-" + hashlib.sha256(target.encode("utf-8")).hexdigest()[:20]
        records.setdefault(key, {
            "id": key,
            "municipio": "Meruelo",
            "codigo_ine": "39043",
            "titulo": title,
            "tipo": "documento de planeamiento urbanístico",
            "url": target,
            "inventory_url": page_url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not records:
        raise ValueError(f"No planning documents found on official PGOU page: {page_url}")
    return list(records.values())


class MerueloAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared, all-category Gestiona reader and its pagination."""
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))

    def _write_planning(self, out_jsonl: Path) -> dict:
        response = requests.get(PGOU_URL, timeout=30, headers={"User-Agent": "homes-municipio-meruelo/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != MUNICIPAL_HOST:
            raise ValueError(f"Unexpected planning page redirect: {response.url}")
        rows = parse_planning_inventory(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "official_pgou_document_inventory"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_planning(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_planning(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
