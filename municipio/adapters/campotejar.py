"""Municipal portal adapter for Campotéjar (Granada)."""
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class CampotejarAyuntamientoAdapter(AyuntamientoAdapter):
    """Planning feed is not verified; notices are read by shared Gestiona reader."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
