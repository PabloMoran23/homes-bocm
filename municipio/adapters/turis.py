"""Turís municipal adapter; notices are read by the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class TurisAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str = "turis", config: dict[str, Any] | None = None,
                 base_url: str = "https://turis.sedelectronica.es"):
        super().__init__(slug, config, base_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Return every active notice from Turís's official Gestiona board."""
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            insecure_ssl=self.config.get("insecure_ssl") is True,
            user_agent=str(self.config.get("user_agent", "homes-municipio-turis/1.0")),
        )

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No reliable current municipal planning feed verified")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
