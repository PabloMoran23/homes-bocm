"""Adapter shell for Villalbilla de Burgos.

The verified public source is the municipal Gestiona notice board. Its
pagination and notice parsing are handled by ``municipio.gestiona_board``.
No separate public planning inventory or licence register was verified.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class VillalbillaDeBurgosAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal portal adapter; project and licence feeds are not enabled."""

    @staticmethod
    def _empty(path: Path, reason: str) -> dict[str, object]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "coverage": "disabled", "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl, "No se verificó un registro público municipal de licencias.")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl, "No se verificó un feed público específico de planeamiento.")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)
