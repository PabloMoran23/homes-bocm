"""Adapter shell for Igüeña; announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class IguenaAyuntamientoAdapter(AyuntamientoAdapter):
    """The official municipal sede publishes its current board at ``/board/``.

    No independent, reliable municipal planning inventory was verified. The
    project and licence methods are intentionally inert because those feeds are
    disabled in the manifest.
    """

    @staticmethod
    def _empty(path: Path) -> dict[str, int | bool]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)
