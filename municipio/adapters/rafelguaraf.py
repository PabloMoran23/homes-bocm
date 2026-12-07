"""Adapter shell for Rafelguaraf; announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class RafelguarafAdapter(AyuntamientoAdapter):
    """The municipal planning/licence registers are not verified as public feeds."""

    def _disabled(self, out_jsonl: Path, resource: str) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {
            "status": "disabled",
            "rows": 0,
            "reason": f"No verified public {resource} feed for Rafelguaraf",
        }

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl, "planning/project")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl, "licence")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
