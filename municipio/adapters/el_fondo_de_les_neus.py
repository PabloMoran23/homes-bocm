"""Adapter shell for El Fondó de les Neus / Hondón de las Nieves.

The official notice board is Gestiona and is read by the shared
``municipio.gestiona_board`` reader. No public project or granted-licence feed
was verified, so those pipeline steps are intentionally disabled in the
municipal manifest.
"""

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class ElFondoDeLesNeusAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal adapter; notice capture uses the shared Gestiona reader."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0, "reason": "no feed verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0, "reason": "no planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
