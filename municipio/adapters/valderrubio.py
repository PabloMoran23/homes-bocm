"""Valderrubio has no verified public planning or licence inventory."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class ValderrubioAyuntamientoAdapter(AyuntamientoAdapter):
    """Keep disabled project/licence steps safe while anuncios use Gestiona."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"status": "disabled", "rows": 0, "reason": "No verified official municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"status": "disabled", "rows": 0, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
