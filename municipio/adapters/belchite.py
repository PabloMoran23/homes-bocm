"""Configuración del adaptador de Belchite.

Los anuncios usan el lector Gestiona compartido. No se declara una captura de
proyectos o licencias mientras no haya un inventario público fiable de esos
expedientes municipales.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class BelchiteAyuntamientoAdapter(AyuntamientoAdapter):
    """Adaptador municipal; proyectos y licencias están desactivados."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://belchite.sedelectronica.es")

    @staticmethod
    def _empty(path: Path, reason: str) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No se verificó un registro público fiable de licencias municipales")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "SIUa/ICEARAGON ofrece cartografía vigente, no un feed de proyectos municipales")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
