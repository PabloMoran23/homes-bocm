"""Adapter shell for Larraga.

Larraga uses Gestiona for official notices, so ``anuncios_runner`` uses the
shared Gestiona reader. No separate municipal planning or licence inventory
was verified; the corresponding manifest feeds are disabled.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class LarragaAdapter(AyuntamientoAdapter):
    """Concrete portal adapter; project and licence feeds are not configured."""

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
