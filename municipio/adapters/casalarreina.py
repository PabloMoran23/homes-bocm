"""Adapter for Casalarreina's official Gestiona notice board."""
from __future__ import annotations

from pathlib import Path
from typing import Any
import hashlib
import json

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SIU_URL = "https://siu.larioja.org/mapa_municipio.php?cod_ine=042"
PLANNING_ITEMS = (
    "Plan General Municipal",
    "Interpretación del cálculo de los porches en planta baja a efectos de edificabilidad",
    "Mod. Puntual del PGM en Travesía Jardines, 15",
    "Mod. Puntual del PGM en el sector de suelo urbanizable delimitado R-9",
    "Mod. puntual del PGM que afecta a las condiciones de parcela mínima y retranqueos",
    "Mod. Puntual del PGM, condiciones específicas para los usos y actividades en SNU",
    "Mod.Puntual del PGM, intensidad máxima, reservas mínimas y usos compatibles en S.Urbanizable Delim",
    "Mod. Puntual del PGM en Palacio Pobes, Pº La Florida 11",
    "Plan Parcial del Sector R-4",
)


class CasalarreinaAyuntamientoAdapter(AyuntamientoAdapter):
    """Use the shared Gestiona reader for the complete municipal notice board."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = []
        for title in PLANNING_ITEMS:
            key = "casalarreina-siu-" + hashlib.sha256(title.encode("utf-8")).hexdigest()[:16]
            rows.append({
                "id": key, "municipio": "Casalarreina", "codigo_ine": "26042",
                "titulo": title, "tipo": "inventario de planeamiento urbanístico",
                "url": SIU_URL, "inventory_url": SIU_URL, "source": "Gobierno de La Rioja SIU",
                "origen": "inventario_planeamiento", "publication_ready": False,
                "geometry_status": "unavailable",
            })
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "municipal_planning_inventory_titles; documents_not_downloaded"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
