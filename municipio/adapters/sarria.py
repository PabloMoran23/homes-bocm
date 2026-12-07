"""Adapter for Sarria's official notice board and published planning instrument."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_PAGE = "https://www.sarria.gal/es/concello/admon/urbanismo/normas-subsidiarias-de-planeamento"
SIOTUGA = "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/SARRIA/documents/27834no001.pdf"
NORMATIVA_PDF = "https://www.sarria.gal/es/concello/admon/urbanismo/normas-subsidiarias-de-planeamento/normativa-1/1116-normativa/file"


class SarriaAyuntamientoAdapter(AyuntamientoAdapter):
    """Use shared Gestiona pagination; retain the official planning instrument."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # A single record describes the planning instrument itself. Dates and
        # coordinates are omitted because the cited municipal index gives none.
        row = {
            "id": "sarria-plan-normas-subsidiarias",
            "municipio": "Sarria",
            "codigo_ine": "27057",
            "titulo": "Normas subsidiarias de planeamento de Sarria",
            "tipo": "planeamiento_urbanistico",
            "url": PLANNING_PAGE,
            "url_documento": SIOTUGA,
            "documentos": [
                {"titulo": "Normativa das Normas Subsidiarias", "url": NORMATIVA_PDF},
                {"titulo": "Orde de aprobación definitiva da modificación puntual", "url": SIOTUGA},
            ],
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal_vigente",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se verificó geometría de proyectos individuales.",
        }
        result = self._write(Path(out_jsonl), [row])
        return {**result, "source": PLANNING_PAGE}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
