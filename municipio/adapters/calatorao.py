"""Adapter shell for Calatorao's public municipal portal.

The official notice board is Gestiona and is read by the shared
``municipio.gestiona_board`` reader configured in the manifest.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class CalatoraoAyuntamientoAdapter(AyuntamientoAdapter):
    """Portal adapter; no verified planning feed or public licence register."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read the official Gestiona board with the shared pagination reader."""
        return read_board(board_url)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True, "reason": "No verified reliable planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
