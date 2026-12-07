"""Adapter shell for Villar de Olalla; notices use the shared Gestiona reader."""
from pathlib import Path
from typing import Any
from municipio.adapters.portal import AyuntamientoAdapter


class VillarDeOlallaAdapter(AyuntamientoAdapter):
    """The municipal notice board is Gestiona and needs no custom parser."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "ok", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
