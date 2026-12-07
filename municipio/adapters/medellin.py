"""Medellín uses the shared Gestiona reader for its complete public notice board.

No municipal planning inventory or public licence register was verified, so the
normal project and licence jobs are disabled in the manifest.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class MedellinAyuntamientoAdapter(AyuntamientoAdapter):
    """Portal adapter placeholder for the standard municipal adapter contract."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise RuntimeError("Medellín has no verified public licence feed")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise RuntimeError("Medellín has no verified public licence feed")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        raise RuntimeError("Medellín has no verified municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise RuntimeError("Medellín has no verified municipal planning feed")
