"""Official Amoeiro planning records from the Xunta's SIOTUGA archive."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_ARCHIVE = "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/AMOEIRO/documents/"
MP2_REPORT = ("https://medioambiente.xunta.gal/busca-por-palabra-clave"
              "?_aaeKeyword_WAR_aae__spage=%2Fportlet_action%2Faae%2FdetalleProxecto%3Fid%3D2702"
              "&_aaeKeyword_WAR_aae_accion=descarga&_aaeKeyword_WAR_aae_id=2702"
              "&_aaeKeyword_WAR_aae_idCodigo=14363&p_p_cacheability=cacheLevelPage"
              "&p_p_col_count=1&p_p_col_id=column-2&p_p_id=aaeKeyword_WAR_aae"
              "&p_p_lifecycle=2&p_p_mode=view&p_p_state=normal")
PLAN_RECORDS = (
    {
        "document_id": "26234ca116",
        "title": "Plan Xeral de Ordenación Municipal de Amoeiro (PXOM)",
        "kind": "PXOM",
        "document_url": PLANNING_ARCHIVE + "26234ca116.pdf",
        "approved": "2007-09-07",
        "attachments": [PLANNING_ARCHIVE + "26234no000.pdf"],
        "description": "Documento oficial de aprobación definitiva del PXOM de Amoeiro, disponible en el archivo de planeamiento SIOTUGA.",
    },
    {
        "document_id": "MP1-Vendanova",
        "title": "Modificación puntual número 1 del PXOM de Amoeiro (Vendanova)",
        "kind": "modificación de planeamiento",
        "document_url": "https://www.amoeiro.gal/2014/07/29/aprobacion-definitiva-da-modificacion-puntual-no-1-do-pxom-vendanova/",
        "approved": "2014-07-21",
        "description": "Modificación puntual aprobada definitivamente para incorporar el asentamiento de Vendanova al PXOM, según la Xunta de Galicia.",
    },
    {
        "document_id": "2024AAE2917",
        "title": "Modificación puntual número 2 del PXOM de Amoeiro",
        "kind": "modificación de planeamiento",
        "document_url": MP2_REPORT,
        "approved": None,
        "phase": "evaluación ambiental estratégica simplificada",
        "description": "La Xunta publica el informe ambiental estratégico del expediente 2024AAE2917; el informe no acredita aprobación definitiva de la modificación.",
    },
)


def parse_planning_records() -> list[dict[str, Any]]:
    """Return the identified official plan documents with stable source IDs."""
    records = []
    for source in PLAN_RECORDS:
        document_url = source["document_url"]
        key = "amoeiro-plan-" + hashlib.sha256(document_url.encode("utf-8")).hexdigest()[:16]
        records.append({
            "id": key,
            "municipio": "Amoeiro",
            "codigo_ine": "32002",
            "titulo": source["title"],
            "tipo": source["kind"],
            "fase": source.get("phase", "instrumento de planeamiento publicado"),
            "fecha": None,
            "fecha_aprob": source.get("approved"),
            "fecha_publicacion": None,
            "url": document_url,
            "url_documento": document_url,
            "inventory_url": "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/AMOEIRO/",
            "source": "ayuntamiento",
            "origen": "planeamiento_oficial_siotuga",
            "expediente": source["document_id"],
            "adjuntos": [{"url": url} for url in source.get("attachments", [])],
            "descripcion": source["description"],
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El documento oficial no proporciona geometría de proyecto en este inventario.",
        })
    return records


class AmoeiroAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = parse_planning_records()
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "source": PLANNING_ARCHIVE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se ha verificado un registro público fiable de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
