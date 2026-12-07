"""Adapter shell for Taboadela's disabled project and licence feeds.

The official notice board is Gestiona and is read by ``gestiona_board`` through
the shared announcements runner. No project or licence inventory is configured.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class TaboadelaAyuntamientoAdapter(AyuntamientoAdapter):
    """No-op project/licence adapter while no reliable feed is available."""

    @staticmethod
    def _disabled(out_jsonl: Path, kind: str) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": f"No verified {kind} feed"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl, "public licence")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl, "planning/project")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
