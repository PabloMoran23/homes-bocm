"""Adapter shell for Santa Eugènia's municipal portal.

Public notice capture uses the shared Gestiona reader configured in the
municipal manifest.  The municipal website currently exposes static planning
documents rather than a reliable feed of active planning cases.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class SantaEugeniaAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal adapter; projects and licences are intentionally disabled."""

    @staticmethod
    def _empty(path: Path, reason: str) -> dict[str, object]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl, "No verified current planning-case feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_licencias(out_jsonl)
