"""Adapter shell for Sant Jordi; municipal notices use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class SantJordiAyuntamientoAdapter(AyuntamientoAdapter):
    """The town's e-sede is Gestiona; planning and licences are not enabled."""

    def backfill_proyectos(self, out_jsonl: Path):
        return self._disabled(out_jsonl, "No verified municipal planning inventory")

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
