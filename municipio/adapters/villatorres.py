"""Villatorres municipal portal configuration.

Notices are read by the shared Gestiona reader configured in the manifest.
"""

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class VillatorresAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter shell for this municipality's shared Gestiona notice board."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Expose the same complete, unfiltered board read for adapter mode."""
        return read_board(board_url, delay_s=0)
