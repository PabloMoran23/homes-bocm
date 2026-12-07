"""Real (Valencia): no independently verified planning feed.

Public notices are read by the shared Gestiona reader configured in the manifest.
"""
from __future__ import annotations

from pathlib import Path
from municipio.adapters.portal import AyuntamientoAdapter


class RealAyuntamientoAdapter(AyuntamientoAdapter):
    def _empty(self, path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un feed fiable de planeamiento"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
