"""Ocaña's official Gestiona notice board; no separate project inventory verified."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class OcanaAyuntamientoAdapter(AyuntamientoAdapter):
    """The notice capture is handled by the shared Gestiona reader."""

    def backfill_proyectos(self, out_jsonl: Path):
        return self._disabled(out_jsonl, "No verified separate municipal planning inventory/feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str):
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
