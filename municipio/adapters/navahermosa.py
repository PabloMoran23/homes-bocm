"""Adapter shell for Navahermosa; announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class NavahermosaAyuntamientoAdapter(AyuntamientoAdapter):
    """The municipality has no verified project or licence feed to ingest."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado un registro público de licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado un registro público de licencias")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado un feed municipal de proyectos")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado un feed municipal de proyectos")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Delegate to the common Gestiona reader if invoked through the adapter."""
        return read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
