"""Adapter shell for Cuadros.

Cuadros's official announcement board is Gestiona and is read by the shared
``municipio.gestiona_board`` reader. No verified project or licence feed was
available when this adapter was researched; those manifest steps are disabled.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class CuadrosAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal adapter; announcements are captured by the shared Gestiona reader."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://cuadros.sedelectronica.es")

    @staticmethod
    def _write_empty(path: Path, status: str, reason: str) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": status, "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "disabled", "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "disabled", "No verified municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
