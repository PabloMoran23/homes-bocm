"""Municipal adapter for Arcas, Cuenca.

Planning and licence feeds are disabled until the municipality exposes a
reliable public inventory. The official Gestiona announcement board is read by
the shared ``municipio.gestiona_board`` reader.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import read_board


class ArcasAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str):
        return read_board(board_url)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public feed"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)
