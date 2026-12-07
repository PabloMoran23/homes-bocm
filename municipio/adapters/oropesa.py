"""Adapter shell for Oropesa; announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class OropesaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://oropesadetoledo.sedelectronica.es")

    @staticmethod
    def _disabled(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public planning or licence feed"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._disabled(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._disabled(out_jsonl)
