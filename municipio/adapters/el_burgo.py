"""Adapter shell for El Burgo; municipal announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class ElBurgoAyuntamientoAdapter(AyuntamientoAdapter):
    """The municipality has no verified public planning or licence feed."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        raise RuntimeError("No se ha verificado un feed municipal fiable de proyectos")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise RuntimeError("No se ha verificado un registro público municipal de licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
