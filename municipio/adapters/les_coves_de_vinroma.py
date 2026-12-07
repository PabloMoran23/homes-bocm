"""Adapter shell for Les Coves de Vinromà's official Gestiona portal.

Notices are read by the shared Gestiona reader configured in the manifest.
The municipality has no verified public planning or licence inventory in this
adapter, so those disabled pipeline methods write empty files if invoked.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.gestiona_board import BoardResult, read_board
from municipio.adapters.portal import AyuntamientoAdapter


class LesCovesDeVinromaAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared, all-category Gestiona board reader."""
        return read_board(board_url)
