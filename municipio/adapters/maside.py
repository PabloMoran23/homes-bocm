"""Adapter shell for Maside; public notices use the shared Gestiona reader."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class MasideAyuntamientoAdapter(AyuntamientoAdapter):
    """The notice board is read by ``municipio.gestiona_board``."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0, "reason": "licencias desactivadas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0, "reason": "sin feed fiable verificado"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
