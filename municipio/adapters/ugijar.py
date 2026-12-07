"""Ugíjar official board adapter; notices are read through shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from dataclasses import replace
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class UgijarAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter shell for the official municipal portal and its shared board reader."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The municipal website also links to the Diputación-hosted TA182 board.
        # Its JSF search is not extractable as a static public listing, so retain
        # the verified Gestiona rows while marking the cross-board capture partial.
        result = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        return replace(result, truncated=True)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
