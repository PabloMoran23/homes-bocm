"""Adapter registration for Bedmar y Garcíez.

Public notices are read by the shared Gestiona reader configured in the
municipal manifest. This adapter keeps the normal portal contract available
without inventing planning or licence records.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class BedmarYGarciezAyuntamientoAdapter(AyuntamientoAdapter):
    slug = "bedmar-y-garciez"

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
