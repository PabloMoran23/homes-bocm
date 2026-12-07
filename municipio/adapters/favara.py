"""Favara: shared Gestiona announcement board and no verified project feed."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class FavaraAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter shell for the common portal contract.

    ``anuncios_runner`` uses the shared Gestiona reader from the manifest. The
    method below keeps the same reader available to callers using the adapter
    contract directly.
    """

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://favara.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            user_agent=str(self.config.get("user_agent") or "homes-municipio-anuncios/1.0"),
        )

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
