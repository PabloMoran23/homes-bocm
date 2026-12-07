"""Adapter shell for Cañada; announcement capture uses the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class CanadaAyuntamientoAdapter(AyuntamientoAdapter):
    """No project or licence feed is configured; expose the shared board API."""

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return self._empty(out_jsonl, "No verified municipal project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "disabled": True, "reason": reason}

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)
