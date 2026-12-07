"""Official Algaida notice board and municipal planning inventory."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://ajalgaida.sedelectronica.es/board/"
PLANNING_PAGES = {
    "vigent": "https://ajalgaida.net/ca/normes-subsidiaries-del-municipi-dalgaida",
    "tramit": "https://ajalgaida.net/ca/cataleg-de-patrimoni-del-municipi-dalgaida-aprovacio-provisional",
}
USER_AGENT = "homes-municipio-algaida/1.0"


def parse_planning_pages(pages: dict[str, str]) -> list[dict]:
    """Extract the named plans and their official attachments from page HTML."""
    records: dict[str, dict] = {}
    for kind, source_url in PLANNING_PAGES.items():
        markup = pages.get(kind)
        if not markup:
            raise ValueError(f"Missing official planning page: {kind}")
        soup = BeautifulSoup(markup, "html.parser")
        heading = soup.find("h1")
        if heading is None:
            raise ValueError(f"Planning page has no title: {source_url}")
        title = heading.get_text(" ", strip=True)
        docs = []
        for anchor in soup.select("main a[href]"):
            href = urljoin(source_url, anchor["href"])
            label = anchor.get_text(" ", strip=True)
            if urlparse(href).hostname == "ajalgaida.net" and "/sites/cilma_algaida/files/" in urlparse(href).path:
                docs.append({"titulo": label or Path(urlparse(href).path).name, "url": href})
        # Links from the linked document page may be absent from older or
        # translated versions; retain the official page as the source record.
        key = "algaida-plan-" + hashlib.sha256(source_url.encode()).hexdigest()[:16]
        records[key] = {
            "id": key,
            "municipio": "Algaida",
            "codigo_ine": "07004",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fase": "vigente" if kind == "vigent" else "aprobación provisional",
            "fecha": None,
            "fecha_publicacion": None,
            "url": source_url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "documentos": docs,
            "publication_ready": False,
            "geometry_status": "No se ha verificado geometría de proyectos individuales",
        }
    return list(records.values())


class AlgaidaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://ajalgaida.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared Gestiona reader; all official categories are included."""
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        pages = {}
        for key, url in PLANNING_PAGES.items():
            response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            if urlparse(response.url).hostname != "ajalgaida.net":
                raise ValueError("Unexpected redirect from official planning inventory")
            pages[key] = response.text
        rows = parse_planning_pages(pages)
        self._write(out_jsonl, rows)
        return {"status": "ok", "rows": len(rows), "publication_ready": False, "coverage": "official_current_plan_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
