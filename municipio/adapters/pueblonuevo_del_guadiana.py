"""Adapter shell for the official Pueblonuevo del Guadiana portal.

Public notices are read by the shared Gestiona reader configured in the
manifest. No public planning or licence inventory was verified.
"""
from __future__ import annotations

from pathlib import Path
from municipio.adapters.portal import AyuntamientoAdapter


class PueblonuevoDelGuadianaAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
