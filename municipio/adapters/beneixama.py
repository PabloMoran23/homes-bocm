"""Adapter shell for Beneixama's municipal pipeline.

Public notices are read by the shared Gestiona reader configured in the manifest.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class BeneixamaAyuntamientoAdapter(AyuntamientoAdapter):
    """No verified project or licence inventory; announcements use Gestiona shared reader."""

    def backfill_proyectos(self, out_jsonl: Path):
        return {"count": 0, "disabled": True, "reason": "No reliable public planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        return {"count": 0, "disabled": True, "reason": "No exhaustive public licence register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
