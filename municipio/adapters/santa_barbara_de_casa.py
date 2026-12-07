"""Municipal planning record and shared Gestiona support for Santa Bárbara de Casa."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter

PGOU_PDF = (
    "https://www.santabarbaradecasa.es/export/sites/santabarbara/es/"
    "ayuntamiento/publicaciones-oficiales/.galleries/publicaciones-oficiales/"
    "pgou/02_NORMAS-URBANISTICAS-Y-ORDENANZAS-DILIGENCIADAS.pdf"
)
PGOU_BOJA = "https://www.juntadeandalucia.es/boja/2019/152/29"
PGOU_PAGE = "https://www.santabarbaradecasa.es/es/areas-tematicas/urbanismo/pgou/"


class SantaBarbaraDeCasaAdapter(AyuntamientoAdapter):
    """The board is read by ``municipio.gestiona_board`` from the manifest URL."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.santabarbaradecasa.es")

    @staticmethod
    def planning_records() -> list[dict[str, Any]]:
        record_id = "santa-barbara-de-casa-plan-" + hashlib.sha256(PGOU_PDF.encode()).hexdigest()[:16]
        return [{
            "id": record_id,
            "municipio": "Santa Bárbara de Casa",
            "codigo_ine": "21068",
            "titulo": "Plan General de Ordenación Urbanística de Santa Bárbara de Casa",
            "tipo": "PGOU",
            "fase": "aprobación definitiva y publicación de normativa",
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_aprob": None,
            "url": PGOU_PAGE,
            "url_documento": PGOU_PDF,
            "url_publicacion_oficial": PGOU_BOJA,
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal_vigente",
            "publication_ready": False,
            "geometry_status": "No se verificó geometría enlazada al expediente",
            "lat": None,
            "lon": None,
            "geometry": None,
        }]

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self.planning_records()
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PGOU_PDF, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    @staticmethod
    def _disabled(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "Licencias no forman parte de la captura solicitada"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)
