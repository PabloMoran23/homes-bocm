"""Galaroza official portal adapter.

The public Gestiona notice board is read by the shared ``gestiona_board``
reader. This adapter exists for the common portal contract; no public planning
or licence register was verified for project capture.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class GalarozaAyuntamientoAdapter(AyuntamientoAdapter):
    """No-op project/licence adapter while those municipal feeds are absent."""

    @staticmethod
    def _empty(path: Path, reason: str) -> dict[str, object]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl, "No verified public planning project inventory")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_licencias(out_jsonl)
