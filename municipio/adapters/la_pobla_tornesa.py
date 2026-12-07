"""Adapter for La Pobla Tornesa's official public notice board.

The municipal electronic office uses Gestiona, so announcements are read by
the shared ``municipio.gestiona_board`` reader configured in the manifest.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class LaPoblaTornesaAdapter(AyuntamientoAdapter):
    slug = "la-pobla-tornesa"

    @staticmethod
    def _write_empty(path: Path) -> dict[str, int | bool]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, int | bool]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, int | bool]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, int | bool]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, int | bool]:
        return self.backfill_licencias(out_jsonl)
