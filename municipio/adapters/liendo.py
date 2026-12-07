"""Official Liendo planning inventory and adapter contract."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PLANNING_URL = "https://aytoliendo.org/ayuntamiento/plan-general-de-ordenacion-urbana/"
BOARD_URL = "https://liendo.sedelectronica.es/board/"
_ALLOWED_HOST = "aytoliendo.org"


def parse_planning_inventory(page: str, page_url: str = PLANNING_URL) -> list[dict]:
    """Return the municipality's named PGOU as one record with its source files."""
    if urlparse(page_url).hostname != _ALLOWED_HOST:
        raise ValueError("Unexpected planning inventory host")
    soup = BeautifulSoup(page, "html.parser")
    documents: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        title = anchor.get_text(" ", strip=True)
        if parsed.scheme != "https" or parsed.hostname != _ALLOWED_HOST:
            continue
        if not parsed.path.lower().endswith(".pdf") or "/wp-content/uploads/" not in parsed.path:
            continue
        documents.setdefault(href, {"titulo": title or Path(parsed.path).name, "url": href})
    if not documents or not any("T3_NORMATIVA" in doc["url"] for doc in documents.values()):
        raise ValueError("Official PGOU document inventory missing or changed")
    record_id = "liendo-pgou-" + hashlib.sha256(PLANNING_URL.encode()).hexdigest()[:20]
    return [{
        "id": record_id,
        "municipio": "Liendo",
        "codigo_ine": "39036",
        "titulo": "Plan General de Ordenación Urbana de Liendo",
        "tipo": "planeamiento_urbanistico",
        "url": PLANNING_URL,
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento",
        "documentos": list(documents.values()),
        "publication_ready": False,
        "geometry_status": "unavailable",
    }]


class LiendoAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for Liendo; notices use the shared Gestiona reader."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(
            PLANNING_URL,
            timeout=30,
            headers={"User-Agent": "homes-municipio-liendo/1.0"},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != _ALLOWED_HOST:
            raise ValueError("Unexpected planning inventory redirect")
        rows = parse_planning_inventory(response.text, response.url)
        self._write(out_jsonl, rows)
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "current_planning_document_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        self._write(out_jsonl, [])
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> None:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                          encoding="utf-8")
