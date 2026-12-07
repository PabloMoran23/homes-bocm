"""Landete municipal portal adapter.

The public notice board is Gestiona and is read by the shared
``municipio.gestiona_board`` reader configured in the municipal manifest.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class LandeteAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter identity for the municipal manifest; projects/licences disabled."""

    @staticmethod
    def _empty(path: Path) -> dict[str, int | str]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)
