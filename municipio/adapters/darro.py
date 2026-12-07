"""Darro adapter; notices are read by the shared Gestiona board reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class DarroAyuntamientoAdapter(AyuntamientoAdapter):
    """No verified municipal project or licence feed is currently exposed."""

    @staticmethod
    def _write_empty(path: Path) -> dict[str, int | bool | str]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "ok", "count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path):
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
