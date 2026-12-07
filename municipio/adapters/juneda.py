"""Adapter for Juneda's official municipal portal.

Project and licence feeds are disabled in the manifest; the announcement board
is read by the shared Gestiona reader.
"""

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class JunedaAyuntamientoAdapter(AyuntamientoAdapter):
    """Juneda portal adapter (municipal notices use the shared reader)."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0}
