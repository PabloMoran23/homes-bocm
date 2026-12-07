"""Ibias municipal notice board and verified planning instrument."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class IbiasAyuntamientoAdapter(AyuntamientoAdapter):
    """Public Gestiona board and the municipality's published planning norms."""

    slug = "ibias"
    BOARD_URL = "https://ibias.sedelectronica.es/board/"
    PLANNING_REGISTRY = (
        "https://www.asturias.es/temas/vivienda-territorio/"
        "gestion-urbanistica-y-registro-planeamiento/visor-gestion-urbanistica"
    )
    PLANNING_DOCUMENT = (
        "https://www.asturias.es/bopa/disposiciones/repositorio/"
        "LEGISLACION08/66/3/001U001CIX0002.pdf"
    )

    def __init__(self, slug: str = "ibias", config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.ibias.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def planning_rows() -> list[dict[str, Any]]:
        """Return the published municipal planning instrument, not an inferred project."""
        return [{
            "id": "ibias-planeamiento-normas-subsidiarias-1999",
            "municipio": "Ibias",
            "codigo_ine": "33028",
            "titulo": "Normas Subsidiarias de Ibias",
            "tipo": "planeamiento_urbanistico",
            "fecha_publicacion": "1999-02-27",
            "url": IbiasAyuntamientoAdapter.PLANNING_DOCUMENT,
            "source": "Principado de Asturias, BOPA",
            "origen": "instrumento_urbanistico_vigente_publicado",
            "registro_planeamiento_url": IbiasAyuntamientoAdapter.PLANNING_REGISTRY,
        }]

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(path.suffix + ".tmp")
        temp.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        temp.replace(path)
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self.planning_rows())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).write_text(json.dumps({"source": self.PLANNING_REGISTRY, **result}, indent=2), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self.backfill_licencias(out_jsonl)
        Path(state_path).write_text(json.dumps(result, indent=2), encoding="utf-8")
        return result
