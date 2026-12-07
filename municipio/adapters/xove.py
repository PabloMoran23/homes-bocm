"""Adapter for Xove's SIOTUGA planning inventory.

Public notices are on the municipal Gestiona board and use the shared reader.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PLANNING_INVENTORY = "https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES"
INE_CODE = "27025"


def parse_planning_inventory(document: str, source_url: str = PLANNING_INVENTORY) -> list[dict]:
    """Return Xove's official general-planning inventory row, if present."""
    soup = BeautifulSoup(document, "html.parser")
    rows: dict[str, dict] = {}
    for row in soup.select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 6 or cells[0].get_text(" ", strip=True) != INE_CODE:
            continue
        title = cells[2].get_text(" ", strip=True)
        date = cells[3].get_text(" ", strip=True)
        status = cells[4].get_text(" ", strip=True)
        link = cells[5].select_one("a[href]")
        if not title or not link:
            continue
        date = date if len(date) == 10 and date[4] == "-" and date[7] == "-" else None
        inventory_url = urljoin(source_url, link["href"])
        stable_key = hashlib.sha256(f"{INE_CODE}|{inventory_url}".encode()).hexdigest()[:20]
        rows[stable_key] = {
            "id": f"xove-planning-{stable_key}",
            "municipio": "Xove",
            "codigo_ine": INE_CODE,
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fecha_publicacion": date,
            "estado": status,
            "url": inventory_url,
            "inventory_url": source_url,
            "source": "SIOTUGA Xunta de Galicia",
            "origen": "inventario_planeamiento_general",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
    if not rows:
        raise ValueError(f"SIOTUGA no devolvió el registro oficial de Xove ({source_url})")
    return list(rows.values())


class XoveAyuntamientoAdapter(AyuntamientoAdapter):
    def _planning(self) -> list[dict]:
        url = str(self.config.get("planning_inventory_url") or PLANNING_INVENTORY)
        response = requests.get(
            url,
            timeout=30,
            headers={"User-Agent": "homes-municipio-xove/1.0"},
        )
        response.raise_for_status()
        response.encoding = response.apparent_encoding or response.encoding
        return parse_planning_inventory(response.text, response.url)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, self._planning())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
