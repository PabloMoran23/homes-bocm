"""Adapter shell for Vilanova de Segrià's official Gestiona notice board.

Notice collection itself uses the shared ``municipio.gestiona_board`` reader.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class VilanovaDeSegriaAdapter(AyuntamientoAdapter):
    """Municipal adapter; announcement pagination is handled by Gestiona."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://vilanovasegria.eadministracio.cat")

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0, "reason": "No verified public planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
