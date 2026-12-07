"""Adapter metadata for El Pedernoso; announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from municipio.adapters.portal import AyuntamientoAdapter


class ElPedernosoAyuntamientoAdapter(AyuntamientoAdapter):
    """No planning/licence source is verified; the official board is Gestiona."""

    def _disabled(self, out_jsonl: Path, reason: str) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl, "No verified municipal planning inventory/feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
