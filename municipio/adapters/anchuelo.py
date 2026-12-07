"""Anchuelo portal adapter.

The official notice board is Gestiona and is read by the shared
``municipio.gestiona_board`` reader. This adapter exists for the standard
municipal portal contract; no reliable current planning inventory or public
licence register was verified for Anchuelo.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class AnchueloAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal portal methods; planning and licences are disabled in manifest."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(
            out_jsonl,
            "No reliable current planning inventory; municipal pages are informational and undated or historical",
        )

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
