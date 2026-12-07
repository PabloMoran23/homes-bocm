"""Adapter for Puente de Domingo Flórez's official Gestiona e-sede."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class PuenteDeDomingoFlorezAyuntamientoAdapter(AyuntamientoAdapter):
    """The municipal notice board uses the shared Gestiona reader."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)
