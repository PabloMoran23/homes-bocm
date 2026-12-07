"""Official Entrimo planning record and disabled licence capture."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter

SIOTUGA_INVENTORY = "https://siotuga.xunta.gal/siotuga/urb?lang=es_ES"
PXOM_APPROVAL = (
    "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/ENTRIMO/"
    "documents/27890no000.pdf"
)


class EntrimoAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the verified municipal planning record.

    Announcements use the shared Gestiona reader configured in the manifest.
    """

    def _plan(self) -> dict[str, Any]:
        return {
            "id": "entrimo-plan-pxom-2014",
            "municipio": "Entrimo",
            "codigo_ine": "32030",
            "titulo": "Plan xeral de ordenación municipal de Entrimo (PXOM)",
            "tipo": "Plan xeral de ordenación municipal",
            "fase": "aprobación definitiva",
            "fecha": None,
            "fecha_aprob": "2014-08-29",
            "fecha_publicacion": "2014-09-11",
            "url": SIOTUGA_INVENTORY,
            "url_documento": PXOM_APPROVAL,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_siotuga",
            "publication_ready": False,
            "lat": None,
            "lon": None,
            "geometry": None,
            "geometry_status": "No se verificó geometría del expediente en el inventario",
        }

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(self._plan(), ensure_ascii=False) + "\n", encoding="utf-8")
        return {
            "status": "ok",
            "rows": 1,
            "source": SIOTUGA_INVENTORY,
            "publication_ready": False,
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
