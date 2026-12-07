"""Adapter for Madrigal de las Altas Torres' public municipal services."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class MadrigalDeLasAltasTorresAdapter(AyuntamientoAdapter):
    """Use the shared Gestiona reader for the town's official notice board."""

    slug = "madrigal-de-las-altas-torres"

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0}

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read every page of the official board without semantic filtering."""
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
