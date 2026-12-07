"""Official Torrente de Cinca planning reference and adapter contract."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_ARCHIVE = "https://idearagon.aragon.es/archivoSIUa/ConsultaDocumento?CODEXP=CPU-22%2F2012%2F30&FECHA=10%2F04%2F2012"
PLANNING_DECISION = "https://idearagon.aragon.es/inventarioSIUa/ConsultaDocumento?CODEXP=CPU-22%2F2023%2F31&FECHA=14%2F06%2F2023"


class TorrenteDeCincaAdapter(AyuntamientoAdapter):
    """Municipal planning output; notices use the shared Gestiona reader."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://torrentedecinca.sedelectronica.es")

    @staticmethod
    def planning_rows() -> list[dict[str, Any]]:
        return [{
            "id": "torrente-cinca-plan-" + hashlib.sha256(PLANNING_ARCHIVE.encode()).hexdigest()[:16],
            "municipio": "Torrente de Cinca", "codigo_ine": "22234",
            "titulo": "Texto refundido del Plan General de Ordenación Urbana de Torrente de Cinca",
            "tipo": "PGOU", "fase": "texto refundido",
            "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
            "url": PLANNING_ARCHIVE, "url_documento": PLANNING_DECISION,
            "source": "Gobierno de Aragón SIUa", "origen": "planeamiento_municipal",
            "expediente": "CPU-22/2012/30",
            "descripcion": "Instrumento municipal de planeamiento. Archivo oficial SIUa de Aragón; acuerdo del Consejo Provincial de Urbanismo de 14/06/2023 sobre modificación aislada nº 3 consultable en el inventario SIUa.",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registro consultado no aporta geometría del proyecto.",
        }]

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        rows = self.planning_rows()
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_ARCHIVE, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias."}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
