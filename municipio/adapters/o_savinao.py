"""O Saviñao planning inventory from the Xunta's SIOTUGA."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

SIOTUGA_URL = "https://siotuga.xunta.gal/siotuga/urb?lang=es_ES"
INE_CODE = "27058"
MUNICIPALITY = "O Saviñao"


def parse_planning_inventory(page: str, source_url: str = SIOTUGA_URL) -> list[dict[str, Any]]:
    """Return the verified general plan entry; fail closed if it disappears."""
    soup = BeautifulSoup(page, "html.parser")
    matches = []
    for row in soup.select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 5 or cells[0].get_text(" ", strip=True) != INE_CODE:
            continue
        matches.append((cells, row))
    if len(matches) != 1:
        raise ValueError(f"SIOTUGA expected one planning row for {INE_CODE}; found {len(matches)}")

    cells, row = matches[0]
    title = cells[2].get_text(" ", strip=True)
    approval_date = cells[3].get_text(" ", strip=True)
    status = cells[4].get_text(" ", strip=True)
    if title != "Normas subsidiarias de planeamiento" or approval_date != "1983-12-16" or not status:
        raise ValueError("SIOTUGA O Saviñao planning entry changed; review before capture")
    inventory_link = row.select_one('a[title="Ir a inventario"][href]')
    if not inventory_link:
        raise ValueError("SIOTUGA O Saviñao record has no municipal planning inventory link")
    inventory_url = urljoin(source_url, inventory_link["href"])
    return [{
        "id": "o-savinao-plan-27058-normas-subsidiarias",
        "municipio": MUNICIPALITY,
        "codigo_ine": INE_CODE,
        "titulo": title,
        "tipo": "planeamiento_general",
        "fase": status,
        "fecha": None,
        "fecha_aprob": approval_date,
        "fecha_publicacion": None,
        "url": source_url,
        "url_documento": inventory_url,
        "source": "xunta_siotuga",
        "origen": "inventario_planeamiento_general",
        "publication_ready": False,
        "geometry_status": "No se ha vinculado geometría a este registro",
    }]


class OSavinaoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://concellodosavinao.sedelectronica.gal")

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(SIOTUGA_URL, timeout=30, headers={"User-Agent": "homes-municipio-o-savinao/1.0"})
        response.raise_for_status()
        page = response.content.decode(response.apparent_encoding or "utf-8", errors="replace")
        return {**self._write(out_jsonl, parse_planning_inventory(page, response.url)), "source": SIOTUGA_URL,
                "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True,
                "reason": "No se ha verificado un registro público y completo de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
