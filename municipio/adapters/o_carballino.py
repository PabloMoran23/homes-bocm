"""Official O Carballiño planning register and Gestiona notice board."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = (
    "https://territorioeurbanismo.xunta.gal/gl/territorio-e-urbanismo/"
    "rexistro-de-ordenacion-do-territorio-e-urbanismo/buscador?provincia=32&concello=625"
)
BOARD_URL = "https://carballino.sedelectronica.gal/board/"


def _iso(value: str) -> str | None:
    value = value.strip()
    if not value or value == "---":
        return None
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


class OCarballinoAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the complete municipal Gestiona board and Xunta planning feed."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.carballino.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # This is a Gestiona site; retain the shared session/AJAX pagination logic.
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))

    @staticmethod
    def parse_planning(html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        table = soup.select_one("table.table--ordenacion-territorio")
        if table is None:
            raise ValueError("Xunta planning register table is missing")
        rows: list[dict[str, Any]] = []
        for tr in table.select("tbody tr"):
            cells = tr.find_all("td", recursive=False)
            if len(cells) < 12:
                raise ValueError("Unexpected row shape in Xunta planning register")
            title = cells[2].get_text(" ", strip=True)
            register = cells[4].get_text(" ", strip=True)
            if not title or not register:
                raise ValueError("Planning entry lacks title or register number")
            attachment = cells[11].select_one("a[href]")
            document_url = urljoin(PLANNING_URL, attachment["href"]) if attachment else None
            approval_date = _iso(cells[7].get_text(" ", strip=True))
            publication_dates = [
                _iso(cells[i].get_text(" ", strip=True)) for i in (8, 9)
            ]
            rows.append({
                "id": "ocarballino-plan-" + hashlib.sha256(register.encode()).hexdigest()[:20],
                "municipio": "O Carballiño",
                "codigo_ine": "32019",
                "titulo": title,
                "tipo": cells[0].get_text(" ", strip=True),
                "fase": cells[1].get_text(" ", strip=True),
                "fecha": approval_date,
                "fecha_aprob": approval_date,
                "fecha_publicacion": next((d for d in publication_dates if d), None),
                "url": PLANNING_URL,
                "url_documento": document_url,
                "source": "xunta",
                "origen": "rexistro_ordenacion_territorio_planeamento",
                "expediente": register,
                "provincia": cells[5].get_text(" ", strip=True),
                "competencia_aprobacion": cells[6].get_text(" ", strip=True),
                "fecha_inscripcion": _iso(cells[3].get_text(" ", strip=True)),
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "No geometry published in the register row",
            })
        if not rows:
            raise ValueError("Xunta register returned no O Carballiño planning entries")
        return rows

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(
            PLANNING_URL,
            timeout=30,
            headers={"User-Agent": "homes-municipio-o-carballino/1.0"},
        )
        response.raise_for_status()
        rows = self.parse_planning(response.text)
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No municipal licence register verified"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
