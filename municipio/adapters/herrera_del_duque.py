"""Municipal data adapter for Herrera del Duque.

Its official electronic notice board is a Gestiona board, so notices use the
shared session-aware reader and its Wicket pagination handling.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class HerreraDelDuqueAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the complete official municipal notice board."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The URL is the board linked by Herrera del Duque's own municipal
        # website. Never merge same-name municipalities' electronic seats.
        return read_board(board_url)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
