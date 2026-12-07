"""Adapter for Hinojos; public notice capture uses the shared Gestiona reader."""
from __future__ import annotations

import json
from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class HinojosAyuntamientoAdapter(AyuntamientoAdapter):
    """Hinojos portal adapter; no verified planning or licence feed is exposed."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified municipal planning inventory/feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "ok", "count": 0, "disabled": True, "reason": reason}
