"""Adapter shell for Zalamea la Real; announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class ZalameaLaRealAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal portal adapter with no verified projects or licence feed."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Kept for the common portal contract. The manifest selects the shared
        # Gestiona reader, which uses the same source and preserves Wicket paging.
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))

    @staticmethod
    def _write_empty(out_jsonl: Path, reason: str) -> dict:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl, "No verified municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
