"""Adapter shell for Puebla de Sancho Pérez.

Official notices are read by the shared Gestiona reader configured in the
municipal manifest. No reliable project or granted-licence feed was verified.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class PueblaDeSanchoPerezAyuntamientoAdapter(AyuntamientoAdapter):
    """No project/licence source is currently exposed as a verified feed."""

    @staticmethod
    def _empty(path: Path) -> dict[str, int | bool | str]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public feed"}

    def backfill_proyectos(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)
