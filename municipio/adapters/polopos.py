"""Adapter shell for Polopos; public notices use the shared Gestiona reader."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class PoloposAyuntamientoAdapter(AyuntamientoAdapter):
    """Polopos has no verified public planning or license feed."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug=slug, config=config, base_url=base_url)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("Polopos has no verified public license feed")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("Polopos has no verified public license feed")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("Polopos has no verified public planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("Polopos has no verified public planning feed")
