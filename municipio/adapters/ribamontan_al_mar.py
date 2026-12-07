"""Official planning record and municipal output for Ribamontán al Mar."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter

PLAN_PAGE = "https://www.ribamontanalmar.es/area-ciudadana/plan-general-de-ordenacion-urbana/"
PLAN_DOCUMENTS = "https://www.dropbox.com/scl/fo/7zvy6peo3vwkyy46cmz7t/AHCXLXKX4zZaECTBSw3SNo4?rlkey=7by6qx64g8up893joku4gywzf&dl=0"
INTERPRETATION_PDF = "https://www.ribamontanalmar.es/wp-content/uploads/sites/3/2016/02/20241204_Comunicaci%C3%B3n_Comunicaci%C3%B3n_Criterios-Interpretativos-del-PGOU-de-Ribamont%C3%A1n-al-Mar-Diciembre-2024.pdf"


def planning_record() -> dict[str, Any]:
    """Return the plan record documented by the municipal PGOU page."""
    return {
        "id": "ribamontan-al-mar-proy-pgou-vigente",
        "municipio": "Ribamontán al Mar",
        "codigo_ine": "39061",
        "titulo": "Plan General de Ordenación Urbana de Ribamontán al Mar (PGOU)",
        "tipo": "planeamiento_urbanistico",
        "fase": "vigente",
        "fecha": None,
        "fecha_publicacion": None,
        "url": PLAN_PAGE,
        "url_documento": PLAN_DOCUMENTS,
        "documentos": [
            {"titulo": "Carpeta completa del Plan General", "url": PLAN_DOCUMENTS},
            {"titulo": "Criterios interpretativos de la normativa (diciembre de 2024)", "url": INTERPRETATION_PDF},
        ],
        "source": "ayuntamiento",
        "origen": "planeamiento_municipal",
        "descripcion": "La página municipal ofrece la documentación oficial del PGOU y criterios interpretativos actualizados en diciembre de 2024.",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría del plan asociada a un ámbito concreto.",
    }


class RibamontanAlMarAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or PLAN_PAGE)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [planning_record()])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
