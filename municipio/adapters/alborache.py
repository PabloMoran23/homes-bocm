"""Adapter shell for Alborache; public notices use the shared Gestiona reader."""
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class AlboracheAyuntamientoAdapter(AyuntamientoAdapter):
    """The Gestiona reader captures notices; planning/licence feeds are unverified."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
