"""Adapter shell for Andosilla; the official notice board uses Gestiona."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class AndosillaAyuntamientoAdapter(AyuntamientoAdapter):
    """The notice capture is provided by the shared Gestiona reader."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
