"""Adapter shell for Puente Viesgo's official Gestiona portal."""
from __future__ import annotations

import json
from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class PuenteViesgoAyuntamientoAdapter(AyuntamientoAdapter):
    """The notice board is read by the shared Gestiona reader.

    The municipality publishes its adopted PGOU as static reference material,
    but no reliable current inventory of urban projects or licences was found.
    Those two feeds therefore remain disabled in the manifest.
    """

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified active planning-project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}
