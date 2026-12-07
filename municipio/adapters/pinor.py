"""Piñor municipal adapter; public notices use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class PinorAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://pinor.sedelectronica.gal")

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0, "reason": "No se ha verificado una fuente pública fiable de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0, "reason": "No se ha verificado una fuente pública fiable de proyectos urbanísticos."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            user_agent=str(self.config.get("user_agent", "homes-municipio-pinor/1.0")),
        )
