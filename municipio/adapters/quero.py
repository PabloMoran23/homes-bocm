"""Quero official Gestiona boards, read through the shared board reader."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URLS = (
    "https://tuaytoquero.sedelectronica.es/board/",
    "https://tuaytoquero.sedelectronica.es/board/97521486-f59b-11de-b600-00237da12c6a/",
    "https://tuaytoquero.sedelectronica.es/board/97579028-f59b-11de-b600-00237da12c6a/",
)


class QueroAyuntamientoAdapter(AyuntamientoAdapter):
    """Union of the general, municipal regulations, and budgets boards."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        urls = (board_url, *(url for url in BOARD_URLS if url != board_url))
        by_id: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        for url in urls:
            result = read_board(
                url,
                delay_s=float(self.config.get("request_delay_s") or 0.4),
                insecure_ssl=self.config.get("insecure_ssl") is True,
            )
            clicks += result.clicks
            truncated = truncated or result.truncated
            for record in result.anuncios:
                by_id.setdefault(record["id"], record)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=clicks,
            truncated=truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "disabled", "rows": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
