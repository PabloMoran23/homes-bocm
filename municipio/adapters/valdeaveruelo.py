"""Valdeaveruelo adapter; announcements use the shared Gestiona reader."""
from __future__ import annotations

import json
from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class ValdeaverueloAyuntamientoAdapter(AyuntamientoAdapter):
    """Portal adapter required by the manifest, with shared board capture."""

    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://valdeaveruelo.sedelectronica.es/")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl, "No verified municipal planning feed or project inventory")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl, "No verified public municipal licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
