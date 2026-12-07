"""Municipal publications and planning inventory for Samos."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

BOARD_URL = "https://concellosamos.sedelectronica.gal/board/"
PLANNING_URL = "https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES"
USER_AGENT = "homes-municipio-samos/1.0"


def parse_planning_inventory(page: str, page_url: str = PLANNING_URL) -> list[dict]:
    """Extract SIOTUGA's explicit municipality row, retaining its original status."""
    if urlparse(page_url).hostname != "siotuga.xunta.gal":
        raise ValueError("Unexpected SIOTUGA inventory URL")
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for row in soup.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td", recursive=False)]
        if len(cells) < 6 or cells[0] != "27055":
            continue
        title, date, status = cells[2], cells[3], cells[4]
        if not title:
            continue
        try:
            from datetime import date as date_type
            published = date_type.fromisoformat(date).isoformat()
        except ValueError:
            published = None
        inventory_link = row.select_one('a[href*="inventario.php"]')
        inventory_url = (
            requests.compat.urljoin(page_url, inventory_link["href"])
            if inventory_link else page_url
        )
        stable = hashlib.sha256(f"27055|{title}|{date}".encode()).hexdigest()[:20]
        records.append({
            "id": f"samos-siotuga-{stable}",
            "municipio": "Samos",
            "codigo_ine": "27055",
            "titulo": title,
            "tipo": "planeamiento urbanístico",
            "fecha_aprobacion": published,
            "estado_planeamiento": status,
            "url": inventory_url,
            "inventory_url": page_url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_siotuga",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    return records


class SamosAyuntamientoAdapter(AyuntamientoAdapter):
    """Use shared Gestiona reader for notices and SIOTUGA for planning."""

    def backfill_proyectos(self, out_jsonl: Path):
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "siotuga.xunta.gal":
            raise ValueError("Unexpected SIOTUGA redirect")
        response.encoding = response.apparent_encoding
        records = parse_planning_inventory(response.text, response.url)
        if not records:
            raise ValueError("SIOTUGA did not return the Samos planning record")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {"count": len(records), "written": len(records), "publication_ready": False,
                "coverage": "official_municipal_planning_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public municipal licence feed"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
