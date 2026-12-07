"""Chelva municipal adapter.

Public notices use the shared Gestiona reader configured in manifest.yaml.
No reliable public project or licence inventory was verified for this adapter.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class ChelvaAyuntamientoAdapter(AyuntamientoAdapter):
    """Placeholder for the standard portal contract while those feeds are absent."""

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict[str, object]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "count": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl, "No verified public planning project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)
