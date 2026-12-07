"""Sinarcas public notices and the official municipal planning inventory."""
from __future__ import annotations

import json
from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


PLANNING_SOURCE = (
    "https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/"
    "planeamiento-urbanistico/Comunidad%20Valenciana.pdf"
)
PLANNING_UPDATED = "2025-05-31"


def planning_records() -> list[dict]:
    """Return the Sinarcas row in MIVAU's official planning inventory."""
    return [{
        "id": "sinarcas-plan-general-46232",
        "municipio": "Sinarcas",
        "codigo_ine": "46232",
        "titulo": "Normas Subsidiarias de Sinarcas",
        "tipo": "Normas Subsidiarias",
        "fecha": None,
        "fecha_publicacion": None,
        "anio_planeamiento": 2001,
        "fuente_actualizada": PLANNING_UPDATED,
        "url": PLANNING_SOURCE,
        "source": "MIVAU",
        "origen": "base_datos_planeamiento_general_municipal",
        "publication_ready": False,
        "geometry_status": "No se aporta geometría en esta ficha municipal.",
    }]


class SinarcasAyuntamientoAdapter(AyuntamientoAdapter):
    """Sinarcas uses the shared Gestiona reader for its notice board."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        rows = planning_records()
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {"status": "ok", "rows": len(rows), "source": PLANNING_SOURCE}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
