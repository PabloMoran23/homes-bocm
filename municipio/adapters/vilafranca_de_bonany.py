"""Vilafranca de Bonany municipal adapter.

Public notices are collected by the shared Gestiona reader configured in the
municipal manifest. No verified public licence or incremental projects feed is
available, so those output methods remain empty and their manifest steps are
disabled.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class VilafrancaDeBonanyAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified municipal projects feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
