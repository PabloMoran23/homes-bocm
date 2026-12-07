"""Fasnia adapter; announcements use the shared Gestiona board reader."""
from __future__ import annotations

from municipio.adapters.portal import AyuntamientoAdapter


class FasniaAyuntamientoAdapter(AyuntamientoAdapter):
    """Planning feed is not enabled; licences and schedule are disabled."""

    def backfill_licencias(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'rows': 0, 'disabled': True}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text('', encoding='utf-8')
        return {'rows': 0, 'disabled': True, 'reason': 'No reliable planning project feed'}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
