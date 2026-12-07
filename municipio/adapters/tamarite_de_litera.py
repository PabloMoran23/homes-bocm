"""Tamarite de Litera uses the shared Gestiona reader for its official board."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class TamariteDeLiteraAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter placeholder for the portal contract; no verified planning feed."""

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"status": "ok", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return {"status": "ok", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"status": "ok", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return {"status": "ok", "rows": 0}
