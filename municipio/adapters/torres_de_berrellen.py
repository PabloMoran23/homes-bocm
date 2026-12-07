"""Official current planning inventory for Torres de Berrellén."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


SOURCE = "https://torresdeberrellen.net/areas/urbanismo/"
MUNICIPAL_HOST = "torresdeberrellen.net"
PGOU_TITLE = "Plan General de Ordenación Urbana"


def parse_planning_inventory(page: str, source_url: str = SOURCE) -> list[dict]:
    """Return the published municipal PGOU document, without inferred dates."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        if PGOU_TITLE.casefold() not in title.casefold():
            continue
        target = urljoin(source_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.hostname != MUNICIPAL_HOST:
            continue
        if "/wp-content/uploads/" not in parsed.path:
            continue
        stable = "torres-de-berrellen-plan-" + hashlib.sha256(target.encode()).hexdigest()[:20]
        rows[stable] = {
            "id": stable,
            "municipio": "Torres de Berrellén",
            "codigo_ine": "50262",
            "titulo": title,
            "tipo": "planeamiento_urbanistico_vigente",
            "url": target,
            "inventory_url": source_url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_vigente",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
    return list(rows.values())


class TorresDeBerrellenAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(
            SOURCE,
            timeout=30,
            headers={"User-Agent": "homes-municipio-torres-de-berrellen/1.0"},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != MUNICIPAL_HOST:
            raise ValueError(f"Unexpected planning inventory redirect: {response.url}")
        rows = parse_planning_inventory(response.text, response.url)
        if not rows:
            raise ValueError("No se encontró el PGOU vigente en el inventario municipal")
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
            "coverage": "municipal_current_planning_document",
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
