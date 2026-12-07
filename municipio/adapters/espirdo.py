"""Adapter shell for Espirdo's official Gestiona seat.

Notice capture is handled by the shared Gestiona reader configured in the
municipal manifest. No reliable municipal planning inventory has been
verified, so the optional project and licence methods intentionally emit no
records.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class EspirdoAyuntamientoAdapter(AyuntamientoAdapter):
    slug = "espirdo"
    base_url = "https://espirdo.sedelectronica.es"

    @staticmethod
    def _empty(path: Path, *, reason: str) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "disabled": True, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(
            out_jsonl,
            reason="No se ha verificado un feed confiable de planeamiento municipal.",
        )

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(
            out_jsonl,
            reason="No se ha verificado un registro público y completo de licencias.",
        )

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
