"""Orba uses the shared Gestiona reader for its public notice board.

No verified public planning-project or granted-licence feed is exposed by the
municipality. These empty methods satisfy the common portal contract; both
outputs are disabled in the municipal manifest.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class OrbaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://orba.es")

    @staticmethod
    def _empty(path: Path, reason: str) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified public granted-licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified public urban-planning project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
