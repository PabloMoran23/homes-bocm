"""Adapter shell for Bélmez de la Moraleda.

Public notices are read by the shared Gestiona reader configured in the
municipal manifest. Projects and licences are disabled until reliable feeds
are verified.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class BelmezDeLaMoraledaAdapter(AyuntamientoAdapter):
    """Municipal adapter; notice-board capture is handled by Gestiona."""

    def _disabled(self, resource: str) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0, "reason": f"{resource} feed not verified"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled("licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled("licencias")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled("proyectos")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled("proyectos")
