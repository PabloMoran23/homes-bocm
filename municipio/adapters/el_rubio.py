"""Municipal planning inventory for El Rubio; announcements use Gestiona shared reader."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://www.elrubio.es/es/ayuntamiento/pgou-2016-00001/"
PLANNING_PATH = "/export/sites/elrubio/.galleries/documentos-PGOU/"
OFFICIAL_HOST = "www.elrubio.es"


def parse_planning_inventory(page: str, page_url: str = PLANNING_URL) -> list[dict]:
    """Return every PDF linked from the municipality's dedicated PGOU page."""
    if urlparse(page_url).hostname != OFFICIAL_HOST:
        raise ValueError(f"Unexpected planning inventory host: {page_url}")
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    for anchor in soup.select(f'a[href*="{PLANNING_PATH}"]'):
        title = anchor.get_text(" ", strip=True)
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.hostname != OFFICIAL_HOST or not parsed.path.startswith(PLANNING_PATH):
            continue
        if not title:
            title = parsed.path.rsplit("/", 1)[-1]
        record_id = "el-rubio-pgou-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
        records.setdefault(record_id, {
            "id": record_id,
            "municipio": "El Rubio",
            "codigo_ine": "41084",
            "provincia": "Sevilla",
            "titulo": title,
            "tipo": "documento de planeamiento urbanístico",
            "url": url,
            "inventory_url": page_url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not records:
        raise ValueError("The official PGOU page exposed no planning documents")
    return list(records.values())


class ElRubioAyuntamientoAdapter(AyuntamientoAdapter):
    """Planning feed adapter; public notices are read by municipio.gestiona_board."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": "homes-municipio-el-rubio/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != OFFICIAL_HOST:
            raise ValueError(f"Unexpected planning inventory redirect: {response.url}")
        rows = parse_planning_inventory(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "municipal_pgou_document_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
