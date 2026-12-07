"""Official Pedreguer planning inventory and shared Gestiona board access."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_PAGES = (
    ("https://pedreguer.es/es/informacio-urbanistica/instruments-en-tramitacio/pla-general-estructural", "Plan General Estructural", "en_tramitacion"),
    ("https://pedreguer.es/es/informacio-urbanistica/instruments-aprovats/pla-parcial-oquins", "Plan Parcial Oquins de Uso Industrial", "aprobado"),
)


def parse_planning_pages(pages: dict[str, str]) -> list[dict]:
    """Parse named municipal planning pages supplied as URL -> HTML."""
    records = []
    for source, title, phase in PLANNING_PAGES:
        if source not in pages:
            raise ValueError(f"Missing official planning page: {source}")
        soup = BeautifulSoup(pages[source], "html.parser")
        main = soup.select_one("main")
        if main is None:
            raise ValueError(f"Planning page has no main content: {source}")
        text = " ".join(main.get_text(" ", strip=True).split())
        if title.lower() not in text.lower():
            raise ValueError(f"Planning title not found at {source}")
        docs = []
        for a in main.select("a[href]"):
            href = a.get("href", "")
            if "drive.google.com/drive/folders/" in href or "/d/" in href:
                from urllib.parse import urljoin
                docs.append({"titulo": a.get_text(" ", strip=True), "url": urljoin(source, href)})
        identity = hashlib.sha256(source.encode()).hexdigest()[:16]
        records.append({
            "id": f"pedreguer-plan-{identity}", "municipio": "Pedreguer", "codigo_ine": "03101",
            "titulo": title, "tipo": "planeamiento_urbanistico", "fase": phase,
            "url": source, "source": "ayuntamiento", "origen": "inventario_planeamiento_municipal",
            "descripcion": text, "documentos": docs,
            "publication_ready": False, "geometry_status": "No se publican geometrías verificadas en la página municipal.",
        })
    return records


class PedreguerAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug="pedreguer", config=None, base_url="https://pedreguer.es"):
        super().__init__(slug, config, base_url)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        pages = {}
        for source, _, _ in PLANNING_PAGES:
            req = Request(source, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-pedreguer/1.0")})
            with urlopen(req, timeout=30) as response:
                pages[source] = response.read(2_000_001).decode(response.headers.get_content_charset() or "utf-8")
        return self._write(out_jsonl, parse_planning_pages(pages))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
