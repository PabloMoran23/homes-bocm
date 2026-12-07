"""Adapter shell for Leitza; public notices use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class LeitzaAyuntamientoAdapter(AyuntamientoAdapter):
    """The municipality has no verified public project or licence feed."""

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"status": "disabled", "rows": 0, "reason": "No verified current planning-project feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
