"""Configuración del portal oficial de Tembleque.

El tablón es Gestiona y se lee con el lector compartido.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class TemblequeAyuntamientoAdapter(AyuntamientoAdapter):
    slug = "tembleque"
    base_url = "https://tembleque.sedelectronica.es"

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}
