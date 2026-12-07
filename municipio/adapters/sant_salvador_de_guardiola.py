"""Adapter shell for Sant Salvador de Guardiola's Gestiona portal.

Public notices are read by the shared Gestiona board reader configured in the
municipal manifest. The municipality publishes no separate, reliable project
inventory, so the project and licence outputs stay disabled.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class SantSalvadorDeGuardiolaAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0, "reason": "No reliable public licence register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0, "reason": "The municipal Urbanisme page reports no results and refers planning records to RPUC; no reliable project feed is published"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
