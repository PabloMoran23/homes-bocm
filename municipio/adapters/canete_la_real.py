"""Adapter shell for Cañete la Real.

Public notices use the shared Gestiona reader configured in the manifest.
Project and licence registers are disabled because no reliable public feed was
verified for either dataset.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class CaneteLaRealAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"disabled": True, "reason": "No verified exhaustive municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
