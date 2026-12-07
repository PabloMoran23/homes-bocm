"""Adapter shell for A Pontenova's official Gestiona notice board."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class APontenovaAyuntamientoAdapter(AyuntamientoAdapter):
    """Use the shared Gestiona reader for the complete municipal notice board."""

    def _disabled(self, kind: str) -> dict[str, Any]:
        raise NotImplementedError(f"A Pontenova has no verified {kind} feed")

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled("licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled("licencias")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled("proyectos")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled("proyectos")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
