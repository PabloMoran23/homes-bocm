"""Adapter shell for Puigcerdà; announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class PuigcerdaAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal portal adapter required by the registry.

    The manifest selects the shared Gestiona reader. The methods for projects
    and licences are disabled in this manifest because no reliable public feed
    for either register was verified.
    """

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            user_agent=self.config.get("user_agent", "homes-municipio-puigcerda/1.0"),
        )

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
