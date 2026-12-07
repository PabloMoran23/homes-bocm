"""Bareyo's municipal portal adapter.

Anuncios are read by the shared Gestiona reader configured in the manifest.
"""
from pathlib import Path
import json

from municipio.adapters.portal import AyuntamientoAdapter


class BareyoAyuntamientoAdapter(AyuntamientoAdapter):
    """The municipal site currently has no verified project/license feed."""

    @staticmethod
    def _empty(path: Path) -> dict[str, int | str]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, int | str]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, int | str]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, int | str]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, int | str]:
        return self._empty(out_jsonl)
