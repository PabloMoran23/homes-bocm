"""Adapter shell for Villanueva de Tapia.

Notices are read by the shared Gestiona reader configured in the manifest.
There is no verified public planning or licence inventory to export separately.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class VillanuevaDeTapiaAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal portal adapter; the dedicated notice board uses Gestiona."""

    @staticmethod
    def _empty_output(out_jsonl: Path) -> dict[str, object]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty_output(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self._empty_output(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty_output(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self._empty_output(out_jsonl)
