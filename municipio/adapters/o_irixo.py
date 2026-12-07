"""Portal adapter for O Irixo.

The public notice board is a Gestiona sede, so anuncios_runner uses the shared
Wicket-aware reader. The adapter class remains configured as the portal entry
point required by the municipal ingestion contract.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


class OIrixoAyuntamientoAdapter(AyuntamientoAdapter):
    """O Irixo's portal; no project or licence feed is currently verified."""

    def _disabled(self, kind: str) -> dict[str, Any]:
        return {"status": "skipped", "reason": f"No verified public {kind} feed for O Irixo"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled("licence")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled("licence")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled("planning")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled("planning")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read the full official notice board with the shared Gestiona reader."""
        from municipio.gestiona_board import read_board

        return read_board(board_url)
