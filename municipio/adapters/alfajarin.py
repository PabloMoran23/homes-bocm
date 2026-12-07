"""Alfajarín municipal adapter.

The official notice board is Gestiona, so anuncios_runner uses the shared
``gestiona_board`` reader configured in the municipal manifest.  Project and
licence feeds were not verified and are disabled there.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class AlfajarinAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter shell for the official Alfajarín electronic office."""

    BOARD_URL = "https://alfajarin.sedelectronica.es/board/"

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "count": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
