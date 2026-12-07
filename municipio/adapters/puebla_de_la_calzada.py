"""Adapter shell for Puebla de la Calzada's Gestiona portal.

Notices are read by the shared Gestiona reader configured in the manifest.
"""
from __future__ import annotations

from pathlib import Path
from municipio.adapters.portal import AyuntamientoAdapter


class PueblaDeLaCalzadaAyuntamientoAdapter(AyuntamientoAdapter):
    """The municipal planning and licence feeds are not publicly verified."""

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"count": 0, "disabled": True, "reason": "No verified public licence feed"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"count": 0, "disabled": True, "reason": "No verified public planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
