"""Adapter shell for Cabra del Santo Cristo's official Gestiona portal."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class CabraDelSantoCristoAyuntamientoAdapter(AyuntamientoAdapter):
    """Use the shared Gestiona reader for the municipal notice board."""

    slug = "cabra-del-santo-cristo"
    base_url = "https://cabradelsantocristo.sedelectronica.es"

    def __init__(self, slug: str = slug, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or self.base_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado un feed público de licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado un feed público de licencias")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado un feed vigente de proyectos")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("No se ha verificado un feed vigente de proyectos")
