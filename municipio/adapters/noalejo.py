"""Noalejo adapter.

Announcements use the shared Gestiona reader configured in the municipality
manifest. No separate current project or licence inventory was verified.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class NoalejoAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter shell for the shared portal pipeline; optional feeds are disabled."""

    def _empty(self, output: Path, reason: str) -> dict[str, Any]:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified current municipal planning inventory")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
