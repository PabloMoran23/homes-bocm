"""Covelo municipal portal adapter.

Planning and licence feeds are disabled until a complete, reliable public
inventory is verified. Public notices use the shared Gestiona reader.
"""
from __future__ import annotations

from pathlib import Path
from municipio.adapters.portal import AyuntamientoAdapter


class CoveloAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl, 'No verified public licence register')

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl, 'No verified public licence register')

    def backfill_proyectos(self, out_jsonl: Path):
        return self._empty(out_jsonl, 'No verified structured planning feed')

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl, 'No verified structured planning feed')

    @staticmethod
    def _empty(out_jsonl: Path, reason: str):
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('', encoding='utf-8')
        return {'status': 'disabled', 'rows': 0, 'reason': reason}
