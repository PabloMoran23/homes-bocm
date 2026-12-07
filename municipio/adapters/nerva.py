"""Nerva adapter: shared Gestiona board reader and verified PGOU inventory."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PGOU_URL = "https://www.juntadeandalucia.es/boja/2018/5/6"


class NervaAyuntamientoAdapter(AyuntamientoAdapter):
    """Public municipal sources for Nerva, Huelva."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            insecure_ssl=bool(self.config.get("insecure_ssl", True)),
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            user_agent=str(self.config.get("user_agent", "homes-municipio-nerva/1.0")),
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # Definitive approval of the municipal Plan General; the Junta BOJA page
        # is the authoritative publication and provides a verifiable planning feed.
        rows = [{
            "id": "nerva-pgou-boja-2018-5-6",
            "municipio": "Nerva",
            "codigo_ine": "21052",
            "titulo": "Plan General de Ordenación Urbanística de Nerva",
            "tipo": "planeamiento_urbanistico",
            "fecha_publicacion": "2018-01-08",
            "url": PGOU_URL,
            "source": "ayuntamiento",
            "origen": "aprobacion_definitiva_boja",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }]
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"disabled": True, "reason": "No se verificó un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
