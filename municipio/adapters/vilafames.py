"""Vilafamés announcement board, read with the shared Gestiona client."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class VilafamesAyuntamientoAdapter(AyuntamientoAdapter):
    """The official municipal electronic board is an esPublico Gestiona board."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )

    # The current official site does not expose a verified, structured planning
    # feed. These methods satisfy the common adapter contract; the manifest
    # keeps projects and licences disabled until such a feed is found.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0, "reason": "No verified public planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
