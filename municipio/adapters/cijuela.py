"""Adapter municipal de Cijuela.

La captura de anuncios Gestiona la realiza el lector compartido. Este adapter
mantiene el contrato del portal y no inventa inventarios de proyectos/licencias
que el Ayuntamiento no expone como feed público fiable.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class CijuelaAyuntamientoAdapter(AyuntamientoAdapter):
    """Contrato de portal; anuncios gestionados por ``gestiona_board``."""

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
