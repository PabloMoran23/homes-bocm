"""Official planning inventory for El Carpio de Tajo."""
from __future__ import annotations

import hashlib
import json
import unicodedata
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


SLUG = "el-carpio-de-tajo"
NAME = "El Carpio de Tajo"
INE = "45037"
PLANNING_URL = "https://elcarpiodetajo.es/ayuntamiento/normativa-y-ordenanzas/"


def parse_planning_inventory(document: str, inventory_url: str = PLANNING_URL) -> list[dict]:
    """Return the POM explicitly linked by the municipality's planning page."""
    soup = BeautifulSoup(document, "html.parser")
    records: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        normalized_title = "".join(
            char for char in unicodedata.normalize("NFD", title.casefold())
            if unicodedata.category(char) != "Mn"
        )
        if "plan de ordenacion municipal" not in normalized_title:
            continue
        target = anchor["href"].strip()
        if not target.startswith(("https://", "http://")):
            continue
        key = "el-carpio-plan-" + hashlib.sha256(target.encode("utf-8")).hexdigest()[:16]
        records.setdefault(key, {
            "id": key,
            "municipio": NAME,
            "codigo_ine": INE,
            "titulo": title,
            "tipo": "Plan de Ordenación Municipal",
            "url": target,
            "inventory_url": inventory_url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    return list(records.values())


class ElCarpioDeTajoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.planning_url = str((config or {}).get("planning_url") or PLANNING_URL)
        self.user_agent = str((config or {}).get("user_agent") or "homes-municipio-el-carpio-de-tajo/1.0")

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(
            self.planning_url,
            timeout=30,
            headers={"User-Agent": self.user_agent},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(self.planning_url).hostname:
            raise ValueError("Unexpected planning inventory redirect")
        rows = parse_planning_inventory(response.text, response.url)
        if not rows:
            raise ValueError("No municipal Plan de Ordenación Municipal link found")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {
            "count": len(rows),
            "written": len(rows),
            "publication_ready": False,
            "coverage": "official_current_planning_document_inventory",
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
