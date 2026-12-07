"""Adapter shell for Els Poblets; announcements use the shared Gestiona reader."""

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class ElsPobletsAyuntamientoAdapter(AyuntamientoAdapter):
    """The official municipal board is a Gestiona site (not a custom reader)."""

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return {"status": "disabled", "rows": 0}
