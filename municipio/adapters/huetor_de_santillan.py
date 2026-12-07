"""Adapter shell for Huétor de Santillán's official Gestiona sede.

Notice capture is intentionally handled by the shared Gestiona reader configured
in the municipal manifest. The municipality has no verified public planning or
licence inventory to capture.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class HuetorDeSantillanAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal portal adapter; projects and licences are disabled in the manifest."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        raise RuntimeError("No se ha verificado un inventario público de planeamiento")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise RuntimeError("No se ha verificado un inventario público de planeamiento")

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise RuntimeError("No se ha verificado un registro público de licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise RuntimeError("No se ha verificado un registro público de licencias")
