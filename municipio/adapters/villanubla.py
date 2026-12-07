"""Adapter shell for Villanubla; notices use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class VillanublaAyuntamientoAdapter(AyuntamientoAdapter):
    """No verified planning or licence inventory is exposed for this adapter."""

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"count": 0, "disabled": True, "reason": "No verified public planning inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
