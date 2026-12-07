"""Adapter for Medina de Pomar's official electronic notice board.

Notices are read by the shared Gestiona reader configured in the manifest.
The municipal site currently exposes no reliable structured planning feed.
"""

from __future__ import annotations

from pathlib import Path
from municipio.adapters.portal import AyuntamientoAdapter


class MedinaDePomarAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal portal adapter; the announcements reader is shared Gestiona."""

    def _empty(self, path: Path) -> dict[str, int | str]:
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
