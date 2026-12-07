"""Adapter shell for Chella; announcements use the shared Gestiona reader."""
from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class ChellaAyuntamientoAdapter(AyuntamientoAdapter):
    """No planning or licence inventory is enabled for this municipality."""

    def backfill_licencias(self, out_jsonl: Path):
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return {"count": 0, "disabled": True}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
