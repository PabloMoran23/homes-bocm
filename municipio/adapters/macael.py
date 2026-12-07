"""Macael adapter: official Gestiona notice board and disabled project feeds."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

LEGACY_BOARD_URL = "https://macael.es/Servicios/cmsdipro/index.nsf/tablon_view.xsp?p=Macael"


class MacaelAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://macael.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Use the shared Gestiona reader for the complete current active board.
        result = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        # The former municipal portal has a dedicated categorized board and
        # historical view. Its public page currently returns a server denial,
        # and it needs a reviewed parser before that archive can be merged.
        result.truncated = True
        return result

    @staticmethod
    def _disabled(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(
            out_jsonl,
            "No reliable current municipal planning project feed; the municipal site only exposes historic PGOU documents.",
        )

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register.")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
