"""Utrillas public notices and verified municipal planning record."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://utrillas.sedelectronica.es/board/"
PLANNING_PAGE = "https://utrillas.sedelectronica.es/transparency/f9cfb76d-8463-4377-8c52-447c027ffcaa/"
PLANNING_ARCHIVE = "https://idearagon.aragon.es/archivoSIUa/index.jsp?CMUNIINE=44238&CARPETA=44238_Utrillas"


class UtrillasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://utrillas.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona handles the public list and its session-bound “Mostrar más” pages.
        return read_board(board_url)

    @staticmethod
    def _planning_record() -> dict[str, Any]:
        return {
            "id": "utrillas-pgou-siua-44238",
            "municipio": "Utrillas",
            "codigo_ine": "44238",
            "titulo": "Plan General de Ordenación Urbana de Utrillas",
            "tipo": "planeamiento_urbanistico",
            "fase": None,
            "fecha": None,
            "fecha_publicacion": None,
            "url": PLANNING_PAGE,
            "url_documento": PLANNING_ARCHIVE,
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal_sede_y_archivo_SIUa",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El archivo de planeamiento consultado no expone geometría descargable en la página pública verificada.",
        }

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [self._planning_record()])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self.backfill_proyectos(out_jsonl)
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state_path.write_text(json.dumps({"source": PLANNING_ARCHIVE, "rows": result["rows"]}, ensure_ascii=False, indent=2), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
