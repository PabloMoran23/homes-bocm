"""Adapter shell for Trillo's Gestiona sede.

The municipal notice board is read by the shared Gestiona reader. Project and
licence feeds are disabled because no complete, reliable public feed was found.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class TrilloAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter required by the common portal contract; feeds are disabled."""

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
