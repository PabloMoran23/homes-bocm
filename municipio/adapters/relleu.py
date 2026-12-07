"""Adapter shell for Relleu's official Gestiona portal."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class RelleuAyuntamientoAdapter(AyuntamientoAdapter):
    """The official notice board is read by ``municipio.gestiona_board``."""

    def _write_empty(self, path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self._write_empty(out_jsonl)
        Path(state_path).write_text(json.dumps({"rows": 0}), encoding="utf-8")
        return result

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self._write_empty(out_jsonl)
        Path(state_path).write_text(json.dumps({"rows": 0}), encoding="utf-8")
        return result
