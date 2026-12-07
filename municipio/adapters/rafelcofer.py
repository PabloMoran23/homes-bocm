"""Adapter shell for Rafelcofer's official Gestiona portal.

Announcements are read by the shared Gestiona reader configured in the
municipal manifest. No separate planning or licence feed was verified.
"""
from __future__ import annotations

from pathlib import Path
from municipio.adapters.portal import AyuntamientoAdapter


class RafelcoferAyuntamientoAdapter(AyuntamientoAdapter):
    def _disabled(self, out_jsonl: Path, dataset: str) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": f"No verified public {dataset} feed"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl, "licence")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl, "planning/project")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
