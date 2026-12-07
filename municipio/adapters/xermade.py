"""Adapter shell for Xermade; municipal notices use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class XermadeAyuntamientoAdapter(AyuntamientoAdapter):
    BOARD_URL = "https://concelloxermade.sedelectronica.es/board/"

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://concelloxermade.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Return every active notice from the configured official Gestiona board."""
        return read_board(board_url)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        result = self._write_empty(out_jsonl)
        result["reason"] = "No verified public register of granted licences"
        return result

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        result = self._write_empty(out_jsonl)
        result["reason"] = "No verified municipal planning register; public works page is not a planning feed"
        return result

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
