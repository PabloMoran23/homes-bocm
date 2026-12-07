"""Olula del Río official notice board adapter.

The current electronic board uses Gestiona and is read through the shared
reader. The Diputación de Almería municipal historical index is also public,
but its year groups require an XPages postback; until that archive can be
read, captures are marked truncated to avoid treating the active board as a
complete historical union.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URL = "https://oluladelrio.sedelectronica.es/board/"
ARCHIVE_INDEX_URL = (
    "https://www.dipalme.org/Servicios/cmsdipro/index.nsf/"
    "tablonhp_view.xsp?OpenPage&p=OlulaR"
)


class OlulaDelRioAdapter(AyuntamientoAdapter):
    """Shared Gestiona capture plus an explicit historical-archive gap."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        active = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        # This is intentionally conservative: the public archive index contains
        # year groups but no records in its GET response. Do not mark the union
        # complete until those groups can be expanded and exhausted.
        return BoardResult(
            board_url=board_url,
            anuncios=active.anuncios,
            clicks=active.clicks,
            truncated=True,
        )

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "Licencias no habilitadas; no se verificó un registro público")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "Proyectos no habilitados; no se verificó un feed municipal de planeamiento")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
