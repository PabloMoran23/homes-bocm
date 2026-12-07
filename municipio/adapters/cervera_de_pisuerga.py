"""Adapter shell for Cervera de Pisuerga's Gestiona municipal portal."""
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class CerveraDePisuergaAdapter(AyuntamientoAdapter):
    """Planning and licensing are disabled pending a verifiable public feed."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"count": 0, "disabled": True, "reason": "No verified public planning feed or archive"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
