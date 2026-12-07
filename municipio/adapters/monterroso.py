"""Monterroso municipal planning inventory and shared Gestiona notice board."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
from typing import Any

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://siotuga.xunta.gal/siotuga/urb"
INVENTORY_URL = "https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27032"
INE = "27032"
USER_AGENT = "homes-municipio-monterroso/1.0"


def parse_planning_inventory(page: str) -> list[dict[str, Any]]:
    """Return Monterroso's general-plan entry from the official SIOTUGA table."""
    soup = BeautifulSoup(page, "html.parser")
    matches = []
    for row in soup.select("#inventoryTableSortable tbody tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.select("td")]
        if len(cells) >= 6 and cells[0] == INE:
            matches.append((cells, row))
    if len(matches) != 1:
        raise ValueError(f"SIOTUGA must expose one row for INE {INE}; found {len(matches)}")
    cells, _row = matches[0]
    if "monterroso" not in cells[1].casefold() or "planeamento" not in cells[2].casefold():
        raise ValueError("SIOTUGA Monterroso row changed or no longer describes its plan")
    approval_date = cells[3]
    # SIOTUGA explicitly documents this as the approval date (not a publication date).
    if len(approval_date) != 10 or approval_date[4:5] != "-" or approval_date[7:8] != "-":
        approval_date = None
    key = "monterroso-plan-" + hashlib.sha256(f"siotuga|{INE}".encode()).hexdigest()[:16]
    return [{
        "id": key,
        "municipio": "Monterroso",
        "codigo_ine": INE,
        "titulo": cells[2],
        "tipo": "planeamiento urbanístico general",
        "fase": cells[4],
        "fecha_aprob": approval_date,
        "url": PLANNING_URL,
        "url_documento": INVENTORY_URL,
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_siotuga",
        "publication_ready": False,
        "geometry_status": "No se verificó geometría de proyectos en el inventario SIOTUGA",
        "lat": None,
        "lon": None,
        "geometry": None,
    }]


class MonterrosoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://monterroso.sedelectronica.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """The official Gestiona board is read by municipio.anuncios_runner's shared reader."""
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("SIOTUGA planning table exceeds bounded response size")
            rows = parse_planning_inventory(body.decode(response.headers.get_content_charset() or "utf-8"))
        return {**self._write(out_jsonl, rows), "source": PLANNING_URL, "coverage": "municipal_general_plan_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No se verificó un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
