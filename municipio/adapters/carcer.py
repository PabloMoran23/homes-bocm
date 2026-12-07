"""Adapter shell for Càrcer; notices use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class CarcerAyuntamientoAdapter(AyuntamientoAdapter):
    """The planning and licence inventories are not reliably exposed today."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Kept available for callers that explicitly select the adapter reader;
        # the manifest intentionally selects the shared Gestiona reader.
        return read_board(board_url)

    @staticmethod
    def _disabled(out_jsonl: Path, area: str) -> dict[str, Any]:
        # These endpoints are disabled in the municipal manifest. Avoid
        # inventing empty inventory records if called directly.
        return {"status": "disabled", "area": area, "written": 0,
                "reason": "No reliable public inventory is currently exposed"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "licencias")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "proyectos")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "proyectos")
