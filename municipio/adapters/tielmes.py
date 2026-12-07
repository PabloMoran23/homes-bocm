"""Adapter shell for Tielmes; announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class TielmesAyuntamientoAdapter(AyuntamientoAdapter):
    """The town site has no verified public project or licence inventory."""

    @staticmethod
    def _write_empty(path: Path) -> dict[str, int | str]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "ok", "count": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, int | str]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, int | str]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, int | str]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, int | str]:
        return self._write_empty(out_jsonl)
