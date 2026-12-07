"""Pioz municipal capture adapter.

Notices are read by the shared Gestiona reader. The Junta de Comunidades
planning archive exposes one verified Pioz planning record used for projects.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_DOCUMENT = (
    "https://urbanismo.castillalamancha.es/sites/default/files/expedientes/"
    "2%20-%20Pioz-%20PERIM%20URB%20EL%20BOSQUE%20PLAN-24-09%20Ayto.pdf"
)
PLANNING_INDEX = "https://urbanismo.castillalamancha.es/"


class PiozAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for Pioz's Gestiona notice board and verified planning archive."""

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    @staticmethod
    def planning_records() -> list[dict]:
        identity = hashlib.sha256(PLANNING_DOCUMENT.encode()).hexdigest()[:16]
        return [{
            "id": f"pioz-plan-{identity}",
            "municipio": "Pioz",
            "codigo_ine": "19220",
            "titulo": "Plan Especial de Reforma Interior de Mejora (PERIM), urbanización El Bosque",
            "tipo": "planeamiento_urbanistico",
            "url": PLANNING_DOCUMENT,
            "source": "Junta de Comunidades de Castilla-La Mancha",
            "origen": "archivo_oficial_planeamiento",
            "publication_ready": False,
            "geometry_status": "El documento no se ha procesado para extraer geometría.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {**self._write(out_jsonl, self.planning_records()), "source": PLANNING_INDEX,
                "coverage": "registro oficial de planeamiento: documentos verificados localizados"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {**self._write(out_jsonl, []), "disabled": True,
                "reason": "No se verificó un registro público municipal de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
