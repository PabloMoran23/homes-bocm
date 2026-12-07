"""Municipal adapter for Portillo de Toledo.

The official notice board is a Gestiona board and is read by the shared
``municipio.gestiona_board`` implementation. Planning and licence feeds are
disabled because no reliable municipal inventory was verified.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class PortilloDeToledoAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter shell for the shared Gestiona notice reader."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
