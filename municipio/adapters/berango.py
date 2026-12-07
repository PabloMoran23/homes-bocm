"""Berango: dedicated official Gestiona notice board."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class BerangoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://berango.egoitzaelektronikoa.eus")

    def read_anuncios(self, board_url: str) -> BoardResult:
        result = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0)),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        # The municipality also exposes an /anuncios web feed. Its current
        # public page denies direct anonymous reads (403), so retain the board
        # capture while marking the union incomplete until that feed is readable.
        return BoardResult(result.board_url, result.anuncios, result.clicks, True)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified dedicated planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
