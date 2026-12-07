"""Adapter shell for Losar de la Vera's Gestiona municipal portal.

Anuncios are read by municipio.gestiona_board, the shared Wicket reader.
No public project or licence feed has been verified for this municipality.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class LosarDeLaVeraAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://losardelavera.sedelectronica.es")

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

