"""Adapter shell for Lourenzá's official public planning coverage.

The municipality has no verified, regularly updated project inventory. Notice
capture uses the shared Gestiona reader configured in the manifest.
"""
from __future__ import annotations

import json
from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class LourenzaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://concellodelourenza.sedelectronica.gal")

    @staticmethod
    def _empty(path: Path, reason: str) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified complete public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified current municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
