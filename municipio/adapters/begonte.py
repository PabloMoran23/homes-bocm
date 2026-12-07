"""Begonte's verified municipal portal configuration.

Public notices are read by the shared Gestiona reader from the official sede
board. No independent, reliable planning inventory was found.
"""
from __future__ import annotations

from pathlib import Path
from municipio.adapters.portal import AyuntamientoAdapter


class BegonteAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter shell for the official Gestiona notices board."""

    def backfill_licencias(self, out_jsonl: Path):
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return {"count": 0, "disabled": True, "reason": "No reliable municipal planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
