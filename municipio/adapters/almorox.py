"""Almorox portal adapter.

The official notice board is Gestiona and is read by the shared
``municipio.gestiona_board`` reader. No reliable separate planning feed was
verified, so the project and licence outputs remain disabled in the manifest.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class AlmoroxAyuntamientoAdapter(AyuntamientoAdapter):
    """Minimal portal adapter for the municipality's verified public sources."""

    def _write_empty(self, output: Path, reason: str) -> dict[str, Any]:
        path = Path(output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified municipal planning inventory")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
