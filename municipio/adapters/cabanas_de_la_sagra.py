"""Adapter shell for the Cabañas de la Sagra official Gestiona seat."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class CabanasDeLaSagraAdapter(AyuntamientoAdapter):
    """The notice capture is delegated to the shared Gestiona reader."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            user_agent=self.config.get(
                "user_agent", "homes-municipio-cabanas-de-la-sagra/1.0"
            ),
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado un feed público de planeamiento")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado un feed público de planeamiento")

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("Registro de licencias no verificado; captura desactivada")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("Registro de licencias no verificado; captura desactivada")
