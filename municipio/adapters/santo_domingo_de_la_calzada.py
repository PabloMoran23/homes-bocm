"""Adapter shell for Santo Domingo de la Calzada's official Gestiona board.

The shared ``municipio.gestiona_board`` reader handles all public notice rows and
its Wicket pagination. This adapter exists as the municipality's registered
portal adapter and deliberately adds no notice filters.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, parse_rows


class SantoDomingoDeLaCalzadaAdapter(AyuntamientoAdapter):
    """Municipal adapter; announcements are read by the shared Gestiona reader."""

    slug = "santo-domingo-de-la-calzada"

    @staticmethod
    def parse_board_page(html: str, board_url: str) -> list[dict[str, Any]]:
        """Parse one official board page without filtering its categories."""
        return parse_rows(html, board_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Not used for this Gestiona board; anuncios.enabled selects shared reader."""
        raise NotImplementedError("Use the shared Gestiona board reader")

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("Licencias are disabled for this municipality")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("Licencias are disabled for this municipality")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("No accessible verified municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("No accessible verified municipal planning feed")
