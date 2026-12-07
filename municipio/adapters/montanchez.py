"""Adapter shell for Montánchez.

Public notices use the shared Gestiona reader configured in the manifest.
There is no verified independent project or granted-licence feed to emit.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class MontanchezAyuntamientoAdapter(AyuntamientoAdapter):
    slug = "montanchez"
    base_url = "https://montanchez.sedelectronica.es"

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "reason": "sin feed público verificado"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        out_jsonl.write_text("", encoding="utf-8")
        state_path.write_text('{"rows": 0}\n', encoding="utf-8")
        return {"status": "ok", "rows": 0, "reason": "sin feed público verificado"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "reason": "sin feed de proyectos verificado"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        out_jsonl.write_text("", encoding="utf-8")
        state_path.write_text('{"rows": 0}\n', encoding="utf-8")
        return {"status": "ok", "rows": 0, "reason": "sin feed de proyectos verificado"}
