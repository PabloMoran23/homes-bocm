"""Adapter for Lloret de Vistalegre's municipal sources.

The official notice board is Gestiona and is read through the shared
``gestiona_board`` implementation. No project or licence feed is enabled until
the municipality exposes a reliable, maintained public register.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import read_board


class LloretDeVistalegreAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://ajlloretdevistalegre.net")

    def read_anuncios(self, board_url: str):
        """Use the common cookie and Wicket-aware Gestiona board reader."""
        return read_board(board_url)

    @staticmethod
    def _disabled(out_jsonl: Path, subject: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": f"No verified public {subject} feed"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "planning/project")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
