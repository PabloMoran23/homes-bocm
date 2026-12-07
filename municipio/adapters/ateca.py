"""Ateca municipal adapter; notices are read from its official Gestiona board."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SIUA_PLAN_URL = "https://idearagon.aragon.es/archivoSIUa/index.jsp?CMUNIINE=50038"
ICEARAGON_PLAN_URL = "https://icearagon.aragon.es/fichaDescarga/fichaDescarga_50038.html"
ICEARAGON_PLAN_FILE = "https://icearagon.aragon.es/datosdescarga/descarga.php?file=planeamiento/geodatos/50038.shp.zip"


class AtecaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipality's public electronic notice board."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            user_agent=str(self.config.get("user_agent", "homes-municipio-ateca/1.0")),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        row = {
            "id": "ateca-plan-siua-50038-normas-subsidiarias",
            "municipio": "Ateca",
            "codigo_ine": "50038",
            "titulo": "Normas Subsidiarias Municipales de Ateca",
            "tipo": "normas_subsidiarias",
            "fase": None,
            "fecha": None,
            "fecha_publicacion": None,
            "url": SIUA_PLAN_URL,
            "url_documento": ICEARAGON_PLAN_FILE,
            "documentos": [
                {"titulo": "Planeamiento Urbanístico del Municipio de Ateca: Clasificación de suelo, Uso global (.shp.zip)", "url": ICEARAGON_PLAN_FILE}
            ],
            "source": "gobierno_aragon_siua",
            "origen": "instrumento_planeamiento_municipal",
            "fuente_inventario": ICEARAGON_PLAN_URL,
            "fecha_datos": "2022",
            "descripcion": "Instrumento municipal enlazado desde la web del Ayuntamiento al archivo oficial SIUa. ICEARAGON ofrece los datos vectoriales de clasificación del suelo y uso global, fechados en 2022.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se ha incorporado geometría verificada del instrumento.",
        }
        path.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": SIUA_PLAN_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
