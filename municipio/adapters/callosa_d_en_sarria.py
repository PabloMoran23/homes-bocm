"""Official Callosa d'en Sarrià planning inventory and Gestiona notice board."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


PLANNING_URL = "https://www.callosa.es/el-ayuntamiento/estructura-municipal/concejalias/urbanismo/planeamiento-urbanistico/"
BOARD_URL = "https://callosadensarria.sedelectronica.es/board/"


def parse_planning_inventory(page: str, page_url: str = PLANNING_URL) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    rows = {}
    for link in soup.select("a[href]"):
        href = urljoin(page_url, link["href"])
        parsed = urlparse(href)
        title = link.get_text(" ", strip=True)
        if parsed.hostname != "www.callosa.es" or "/wp-content/uploads/" not in parsed.path or not title:
            continue
        if not parsed.path.lower().endswith(".pdf"):
            continue
        # The official page presents the currently published PGOU and its amendments.
        key = "callosa-plan-" + hashlib.sha256(href.split("#", 1)[0].encode()).hexdigest()[:20]
        rows[key] = {
            "id": key, "municipio": "Callosa d'en Sarrià", "codigo_ine": "03048",
            "titulo": title, "tipo": "planeamiento_urbanistico", "url": href,
            "inventory_url": page_url, "source": "ayuntamiento",
            "origen": "planeamiento_municipal_publicado", "publication_ready": False,
            "geometry_status": "unavailable",
        }
    if not rows:
        raise ValueError("No planning documents found on the official inventory page")
    return list(rows.values())


class CallosaDenSarriaAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "count": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": "homes-municipio-callosa/1.0"}, verify=False)
        response.raise_for_status()
        if urlparse(response.url).hostname != "www.callosa.es":
            raise ValueError("Unexpected planning inventory redirect")
        return self._write(out_jsonl, parse_planning_inventory(response.text, response.url))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
