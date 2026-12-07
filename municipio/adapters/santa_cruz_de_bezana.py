"""Adapter shell for Santa Cruz de Bezana's official Gestiona notice board.

Notice pagination and parsing are handled by the shared Gestiona reader. The
project and licence feeds are disabled until reliable municipal sources are
identified.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class SantaCruzDeBezanaAdapter(AyuntamientoAdapter):
    """Use shared Gestiona board capture and keep disabled feeds empty."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            user_agent=str(
                self.config.get(
                    "user_agent", "homes-municipio-santa-cruz-de-bezana/1.0"
                )
            ),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"rows": 0, "status": "disabled"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(
        self, out_jsonl: Path, state_path: Path
    ) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(
        self, out_jsonl: Path, state_path: Path
    ) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
