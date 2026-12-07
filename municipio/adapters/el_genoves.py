"""Adapter shell for El Genovés, whose notices use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class ElGenovesAyuntamientoAdapter(AyuntamientoAdapter):
    """No independent planning or licence inventory has been verified."""

    def _empty(self, out_jsonl: Path, *, coverage: str) -> dict[str, object]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "disabled": True, "coverage": coverage}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl, coverage="no_verified_public_licence_register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl, coverage="no_verified_municipal_planning_feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)
