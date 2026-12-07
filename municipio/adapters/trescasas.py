"""Trescasas official planning document inventory and Gestiona board adapter."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


URBANISMO_URL = "https://www.aytotrescasas.es/organos-administrativos/secretaria/normativa-urbanistica/"
USER_AGENT = "homes-municipio-trescasas/1.0"


def parse_planning_inventory(document: str, page_url: str = URBANISMO_URL) -> list[dict]:
    """Return the official urban-planning PDF inventory without inferred dates."""
    soup = BeautifulSoup(document, "html.parser")
    content = soup.select_one("#genesis-content") or soup
    records: dict[str, dict] = {}
    for anchor in content.select("a[href]"):
        href = anchor.get("href", "")
        target = requests.compat.urljoin(page_url, href)
        parsed = urlparse(target)
        if parsed.hostname not in {"www.aytotrescasas.es", "aytotrescasas.es"}:
            continue
        if not parsed.path.lower().endswith(".pdf") or "/wp-content/uploads/" not in parsed.path:
            continue
        filename = parsed.path.rsplit("/", 1)[-1]
        # The source puts download buttons next to titles in a separate table
        # cell, so use the published file name as its available document title.
        title = filename.rsplit(".", 1)[0].replace("-", " ").replace("_", " ").strip()
        canonical = target.split("#", 1)[0]
        key = "trescasas-plan-" + hashlib.sha256(canonical.encode()).hexdigest()[:20]
        records.setdefault(key, {
            "id": key,
            "municipio": "Trescasas",
            "codigo_ine": "40207",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "url": canonical,
            "inventory_url": page_url,
            "source": "ayuntamiento",
            "origen": "normativa_urbanistica_municipal",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not records:
        raise ValueError("No planning documents found on the official urban-planning page")
    return list(records.values())


class TrescasasAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipality's official planning index and notice board."""

    def __init__(self, slug: str = "trescasas", config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.urbanismo_url = str(self.config.get("urbanismo_url") or URBANISMO_URL)

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(
            self.urbanismo_url,
            timeout=40,
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname not in {"www.aytotrescasas.es", "aytotrescasas.es"}:
            raise ValueError("Unexpected redirect from official planning page")
        rows = parse_planning_inventory(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "official_urban_planning_document_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)
