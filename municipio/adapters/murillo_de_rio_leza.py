"""Adapter for Murillo de Río Leza's public board and planning inventory."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URL = "https://murilloderioleza.sedelectronica.es/board/"
PLANNING_URL = "https://siu.larioja.org/mapa_municipio.php?cod_ine=099"
PLANNING_RECORDS = (
    ("pgm", "Plan General Municipal"),
    ("modificaciones-puntuales", "Dos modificaciones puntuales del PGM en c/San Antonio y Avda. del Jubera"),
)


class MurilloDeRioLezaAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared Gestiona session/pagination reader without filtering."""
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = [
            {
                "id": f"murillo-rio-leza-planeamiento-{key}",
                "municipio": "Murillo de Río Leza",
                "codigo_ine": "26099",
                "titulo": title,
                "tipo": "planeamiento_urbanistico",
                "url": PLANNING_URL,
                "inventory_url": PLANNING_URL,
                "source": "ayuntamiento",
                "origen": "inventario_planeamiento_siu_la_rioja",
                "publication_ready": False,
                "geometry_status": "unavailable",
            }
            for key, title in PLANNING_RECORDS
        ]
        result = self._write(out_jsonl, rows)
        return {**result, "coverage": "official_planning_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
