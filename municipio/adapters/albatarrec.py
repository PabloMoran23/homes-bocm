"""Verified public planning instrument for Albatàrrec.

The public RPUC is the official planning register for Catalonia. The municipality's
current instrument is identified in Generalitat material as Normes Subsidiàries
del planejament, file 2001/000438/L. No parcel geometry or approval date is inferred.
"""
from __future__ import annotations

import json
from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter

RPUC_URL = "https://dtes.gencat.cat/rpucportal/#/consulta/"
MUNICIPAL_SOURCE = "https://territori.gencat.cat/web/.content/home/06_territori_i_urbanisme/07_observatori_territori/mapa_urbanistic_de_catalunya/mapes_dades_indicadors/dades/segria.pdf"


class AlbatarrecAyuntamientoAdapter(AyuntamientoAdapter):
    def _project_rows(self):
        key = "albatarrec-rpuc-2001-000438-l"
        return [{
            "id": key,
            "municipio": "Albatàrrec",
            "codigo_ine": "25007",
            "titulo": "Normes Subsidiàries del planejament d'Albatàrrec",
            "tipo": "planeamiento urbanístico vigente",
            "expediente": "2001/000438/L",
            "url": RPUC_URL,
            "source_url": MUNICIPAL_SOURCE,
            "source": "RPUC",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }]

    def backfill_proyectos(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        rows = self._project_rows()
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "verified_current_planning_instrument"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
