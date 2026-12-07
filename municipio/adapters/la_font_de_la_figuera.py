"""Adapter shell for La Font de la Figuera municipal services.

The municipal notices board is Gestiona and is read by the shared reader.
No separate reliable planning feed was verified.
"""
from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class LaFontDeLaFigueraAdapter(AyuntamientoAdapter):
    """No-op project/license adapter; announcements use shared Gestiona reader."""

    @staticmethod
    def _empty(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
