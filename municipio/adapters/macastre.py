"""Macastre adapter; municipal notices use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class MacastreAyuntamientoAdapter(AyuntamientoAdapter):
    """No verified municipal project or licence inventory is currently public."""

    def _disabled(self, out_jsonl: Path, reason: str) -> dict[str, object]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._disabled(
            out_jsonl,
            "No verified public municipal planning/project feed; see RESEARCH.md",
        )

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._disabled(
            out_jsonl,
            "No verified public register of granted licences; application forms excluded",
        )

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_licencias(out_jsonl)
