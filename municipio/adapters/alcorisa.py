"""Official Alcorisa planning inventory and no-op legacy portal methods."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_FEED = "https://icearagon.aragon.es/fichaDescarga/fichaDescarga_44014.html"
SIUA_ARCHIVE = "https://idearagon.aragon.es/archivoSIUa/"
OFFICIAL_APPROVAL = "https://www.boa.aragon.es/cgi-bin/EBOA/BRSCGI?CMD=VEROBJ&MLKOB=86478980404&type=pdf"


class AlcorisaAyuntamientoAdapter(AyuntamientoAdapter):
    """Keep the verified municipal planning reference in normal project output."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = [{
            "id": "alcorisa-pgou-44014",
            "municipio": "Alcorisa",
            "codigo_ine": "44014",
            "titulo": "Plan General de Ordenación Urbana de Alcorisa",
            "tipo": "PGOU",
            "fecha_aprob": "2005-07-28",
            "url": PLANNING_FEED,
            "url_documento": OFFICIAL_APPROVAL,
            "archivo_planeamiento": SIUA_ARCHIVE,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_aragon",
            "publication_ready": False,
            "geometry_status": "El feed municipal de ICEARAGON ofrece cartografía temática, no geometría de expediente individual.",
        }]
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_FEED, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
