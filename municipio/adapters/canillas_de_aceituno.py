"""Adapter shell for Canillas de Aceituno's Gestiona municipal portal.

Notice-board reads use the shared Gestiona reader configured in the manifest.
No current municipal planning or licence feed has been verified.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class CanillasDeAceitunoAdapter(AyuntamientoAdapter):
    """Portal adapter; project and licence outputs remain disabled."""

    @staticmethod
    def _empty(path: Path) -> dict[str, object]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self._empty(out_jsonl)
