"""Cheste municipal adapter; notices are read by the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class ChesteAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for Cheste's official Gestiona notice board."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.0)),
            insecure_ssl=self.config.get("insecure_ssl") is True,
            user_agent=str(self.config.get("user_agent", "homes-municipio-cheste/1.0")),
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified municipal planning/project inventory")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
