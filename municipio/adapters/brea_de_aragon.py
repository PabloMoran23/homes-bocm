"""Official planning-document inventory for Brea de Aragón."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


SOURCE = "https://breadearagon.es/oficina-virtual/plan-general-urbano/"
EXPECTED = {
    "PGOU Planos Ordenación de Brea de Aragón": "https://breadearagon.es/download/85/",
    "PGOU Normas Urbanísticas de Brea de Aragón": "https://breadearagon.es/download/84/",
}


def parse_inventory(page: str, page_url: str = SOURCE) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    records = {}
    for link in soup.select("a[href]"):
        title = link.get_text(" ", strip=True)
        if title not in EXPECTED:
            continue
        url = urljoin(page_url, link["href"])
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != "breadearagon.es" or parsed.path != urlparse(EXPECTED[title]).path:
            continue
        key = "brea-de-aragon-plan-" + hashlib.sha256(url.encode()).hexdigest()[:16]
        records[key] = {
            "id": key,
            "municipio": "Brea de Aragón",
            "codigo_ine": "50057",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "url": url,
            "inventory_url": page_url,
            "source": "ayuntamiento",
            "origen": "documento_pgou_municipal",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
    if not records:
        raise ValueError("La página municipal no muestra documentos PGOU reconocidos")
    return list(records.values())


class BreaDeAragonAdapter(AyuntamientoAdapter):
    def _inventory(self):
        response = requests.get(SOURCE, timeout=30, headers={"User-Agent": "homes-municipio/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(SOURCE).hostname:
            raise ValueError("Redirección inesperada en inventario municipal")
        return parse_inventory(response.text, response.url)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, self._inventory())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
