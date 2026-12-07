"""Hervás municipal adapter; public notices use the shared Gestiona reader."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class HervasAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter identity for the municipal portal and its shared notice reader.

    The manifest enables ``anuncios`` with the official board URL, so
    ``municipio.anuncios_runner`` uses ``municipio.gestiona_board.read_board``.
    Hervás has no independently verified public planning inventory or granted
    licences register; those feeds remain disabled.
    """

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public granted-licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
