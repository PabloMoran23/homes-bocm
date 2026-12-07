"""Adapter shell for Cortegada's official Gestiona portal."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class CortegadaAyuntamientoAdapter(AyuntamientoAdapter):
    """The notice board is read by the shared Gestiona reader."""

    slug = "cortegada"
    base_url = "https://cortegada.sedelectronica.es"

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}
