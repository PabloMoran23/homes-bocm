"""Adapter shell for Monreal del Campo's Gestiona public notice board.

The notice board is read by ``municipio.gestiona_board`` through the shared
reader. The remaining project and licence methods intentionally have no feed:
the municipality manifest disables those outputs until an official source is
verified.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class MonrealDelCampoAdapter(AyuntamientoAdapter):
    """Municipal portal adapter; notices come from the shared Gestiona reader."""

    def _no_verified_feed(self, kind: str) -> dict[str, Any]:
        raise NotImplementedError(f"Monreal del Campo no tiene un feed municipal verificado de {kind}")

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._no_verified_feed("licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._no_verified_feed("licencias")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._no_verified_feed("proyectos")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._no_verified_feed("proyectos")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
