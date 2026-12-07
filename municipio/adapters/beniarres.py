"""Beniarrés municipal adapter; notices are read by the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URL = "https://beniarres.sedelectronica.es/board/"


class BeniarresAyuntamientoAdapter(AyuntamientoAdapter):
    """Use the shared complete-board reader and expose no unsupported feeds."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://beniarres.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url or BOARD_URL)

    @staticmethod
    def _write_empty(path: Path, *, feed: str) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "feed": feed}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, feed="licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, feed="proyectos")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
