"""Adapter shell for Vega de Espinareda's municipal portal.

The official notice board is Gestiona, so anuncios_runner uses the shared
Gestiona reader. No reliable public municipal planning or licence inventory
was verified for this adapter.
"""
from __future__ import annotations

from pathlib import Path
from municipio.adapters.portal import AyuntamientoAdapter


class VegaDeEspinaredaAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified reliable municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
