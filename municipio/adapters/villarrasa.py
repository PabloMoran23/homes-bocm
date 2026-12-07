"""Official Villarrasa planning inventory and shared Gestiona announcement board."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

URBANISMO_URL = "https://www.villarrasa.es/es/servicios/urbanismo/"
OFFICIAL_HOST = "www.villarrasa.es"


def parse_inventory(page: str, page_url: str = URBANISMO_URL) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    records = {}
    for anchor in soup.select("#content-interior a[href]"):
        title = anchor.get_text(" ", strip=True)
        target = urljoin(page_url, anchor["href"])
        path = urlparse(target).path
        if (not title or title.casefold() == "urbanismo" or urlparse(target).hostname != OFFICIAL_HOST
                or not path.startswith("/es/servicios/urbanismo/") or path.rstrip("/") == "/es/servicios/urbanismo"):
            continue
        key = "villarrasa-plan-" + hashlib.sha256(target.split("#", 1)[0].encode()).hexdigest()[:20]
        records[key] = {
            "id": key, "municipio": "Villarrasa", "codigo_ine": "21077",
            "titulo": title, "tipo": "planeamiento_urbanistico",
            "url": target.split("#", 1)[0], "inventory_url": page_url,
            "source": "ayuntamiento", "origen": "inventario_planeamiento_municipal",
            "publication_ready": False, "geometry_status": "unavailable",
        }
    if not records:
        raise ValueError("No se encontraron elementos oficiales de planeamiento")
    return list(records.values())


class VillarrasaAyuntamientoAdapter(AyuntamientoAdapter):
    def _get(self, url: str) -> str:
        response = requests.get(url, timeout=30, verify=False,
                                headers={"User-Agent": self.config.get("user_agent", "homes-municipio-villarrasa/1.0")})
        response.raise_for_status()
        if urlparse(response.url).hostname != OFFICIAL_HOST:
            raise ValueError("Redirección fuera del dominio municipal")
        return response.text

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "municipal_planning_inventory"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        rows = parse_inventory(self._get(URBANISMO_URL))
        for row in rows:
            soup = BeautifulSoup(self._get(row["url"]), "html.parser")
            documents = {}
            for anchor in soup.select("#content-interior a[href]"):
                href = urljoin(row["url"], anchor["href"])
                parsed = urlparse(href)
                if parsed.hostname == OFFICIAL_HOST and parsed.path.lower().endswith((".pdf", ".doc", ".docx")):
                    canonical = href.split("#", 1)[0]
                    documents.setdefault(canonical, {"titulo": anchor.get_text(" ", strip=True), "url": canonical})
            row["documentos"] = list(documents.values())
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, insecure_ssl=True,
                          delay_s=float(self.config.get("request_delay_s", 0.4)))
