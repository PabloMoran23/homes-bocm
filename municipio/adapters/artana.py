"""Adapter shell for Artana's disabled project/licence feeds.

Public notices are read by the shared Gestiona reader configured in the
municipal manifest; this adapter deliberately does not implement a second
notices parser.
"""

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class ArtanaAyuntamientoAdapter(AyuntamientoAdapter):
    """Artana adapter; no verified municipal projects feed is available."""

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"rows": 0, "status": "ok"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
