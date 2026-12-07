"""Benamocarra portal adapter.

The official notice board is Gestiona and is read by the shared
``municipio.gestiona_board`` implementation. No reliable municipal planning or
licence feed was verified, so those project outputs stay empty and disabled.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class BenamocarraAyuntamientoAdapter(AyuntamientoAdapter):
    """Use shared Gestiona capture; do not infer missing planning records."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public municipal licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
