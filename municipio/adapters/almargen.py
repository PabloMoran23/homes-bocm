"""Almargen currently uses the shared Gestiona announcement reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class AlmargenAyuntamientoAdapter(AyuntamientoAdapter):
    """Portal adapter retained for the municipal pipeline contract.

    Projects and licences are disabled in the manifest because no reliable
    public feed was verified. Announcement capture is handled by
    ``municipio.gestiona_board``.
    """

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
