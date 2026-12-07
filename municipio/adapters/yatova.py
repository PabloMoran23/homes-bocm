"""Adapter shell for Yátova's official Gestiona notice board.

The shared ``municipio.gestiona_board`` reader owns notice pagination. This
adapter exists for the normal portal registry contract; no verified municipal
planning or licence feed is configured.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class YatovaAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl: Path):
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning-project feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
