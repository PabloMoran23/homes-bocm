"""Adapter shell for San Leonardo de Yagüe's official Gestiona portal.

Municipal notices are read by the shared ``municipio.gestiona_board`` reader.
No independent public project or licence inventory has been verified.
"""
from __future__ import annotations

import json
from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class SanLeonardoDeYagueAyuntamientoAdapter(AyuntamientoAdapter):
    """Keep the normal portal adapter contract without inventing records."""

    @staticmethod
    def _write_empty(path: Path) -> dict[str, int | str]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "ok", "count": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
