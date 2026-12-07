"""Adapter shell for Polinyà de Xúquer.

The verified municipal publication source is its Gestiona announcement board,
read by the shared ``municipio.gestiona_board`` reader. No reliable public
municipal project or licence feed has been verified, so those disabled outputs
remain empty.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class PolinyaDeXuquerAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal adapter; notice capture uses the shared Gestiona reader."""

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
