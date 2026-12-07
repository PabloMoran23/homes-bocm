"""Adapter for Cendea de Olza/Oltza Zendea's municipal portal.

The public announcement board is Gestiona and is read by the shared reader.
No active, structured municipal planning feed was verified.
"""

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class CendeaDeOlzaAdapter(AyuntamientoAdapter):
    slug = "cendea-de-olza"

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return {"status": "disabled", "rows": 0}
