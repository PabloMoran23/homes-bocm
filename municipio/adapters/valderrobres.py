"""Adapter shell for Valderrobres; announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class ValderrobresAyuntamientoAdapter(AyuntamientoAdapter):
    """The official municipal notice board is a standard Gestiona board."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True, "reason": "No verified public planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Expose the same shared reader contract for direct adapter callers."""
        return read_board(board_url)
