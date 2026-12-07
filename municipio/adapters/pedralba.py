"""Municipal portal adapter for Pedralba.

Public announcements are read by the shared Gestiona reader configured in the
manifest. No verified public urban-planning feed is available for this adapter.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class PedralbaAyuntamientoAdapter(AyuntamientoAdapter):
    """Keep the adapter contract while unsupported project/licence feeds stay off."""

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, object]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self._empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self._empty(out_jsonl)
