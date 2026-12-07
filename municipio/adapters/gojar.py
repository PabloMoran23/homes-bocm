"""Adapter for Gójar's official Gestiona electronic notice board."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class GojarAyuntamientoAdapter(AyuntamientoAdapter):
    """Use the shared, paginating reader for all public Gestiona notices."""

    slug = "gojar"

    def __init__(self, slug: str = "gojar", config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug=slug, config=config, base_url=base_url or "https://gojar.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True, "reason": "No se ha verificado un registro público de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True, "reason": "No se ha verificado un feed fiable de proyectos"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
