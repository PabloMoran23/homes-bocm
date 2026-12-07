"""Adapter metadata for Cizur; notices are read by the shared Gestiona reader."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class CizurAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal portal adapter; project and licence feeds are not enabled."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "reason": "sin feed público verificado"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "skipped", "reason": "sin feed público verificado"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "reason": "sin feed público verificado"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "skipped", "reason": "sin feed público verificado"}

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read the official notice board without applying topic filters."""
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
