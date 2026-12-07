"""Sarrión municipal portal adapter.

Notices are collected by the shared Gestiona reader configured in the
municipality manifest. ``read_anuncios`` remains available for callers that
invoke the adapter contract directly.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class SarrionAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the Sarrión official electronic office."""

    slug = "sarrion"
    base_url = "https://sarrion.sedelectronica.es/"

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0, "reason": "No reliable public licence feed verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0, "reason": "No reliable public planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read all pages from the official Gestiona municipal board."""
        return read_board(board_url)
