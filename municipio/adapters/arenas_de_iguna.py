"""Adapter shell for Arenas de Iguña.

Public notices are read by the shared Gestiona reader configured in the
municipal manifest. No reliable structured planning or granted-licence feed
has been verified, so those project/licence backfills intentionally emit no
records if invoked.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class ArenasDeIgunaAdapter(AyuntamientoAdapter):
    slug = "arenas-de-iguna"
    base_url = "https://aytoarenasdeiguna.org"

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified structured municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
