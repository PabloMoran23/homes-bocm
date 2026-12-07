"""Llutxent adapter shell; announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class LlutxentAyuntamientoAdapter(AyuntamientoAdapter):
    """The public notice board is Gestiona and needs no custom parser."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
