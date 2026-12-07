"""Aguadulce municipal portal adapter.

Announcements are read by the shared Gestiona reader configured in the manifest.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class AguadulceAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://aguadulce.sedelectronica.es")

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("Aguadulce no tiene captura de licencias habilitada")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("Aguadulce no tiene captura de licencias habilitada")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("No se verificó un feed municipal fiable de planeamiento")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("No se verificó un feed municipal fiable de planeamiento")
