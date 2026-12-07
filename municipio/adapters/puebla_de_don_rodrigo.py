"""Adapter shell for Puebla de Don Rodrigo's Gestiona notice board."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class PueblaDeDonRodrigoAdapter(AyuntamientoAdapter):
    """The notice board is read by the shared Gestiona reader."""

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"count": 0, "disabled": True, "reason": "No verified public planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
