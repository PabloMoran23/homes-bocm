"""Municipal adapter shell; announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class GarrovillasDeAlconetarAdapter(AyuntamientoAdapter):
    """The official municipal board is read by ``gestiona_board.read_board``."""

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {
            "count": 0,
            "disabled": True,
            "reason": "No reliable complete municipal planning feed verified",
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
