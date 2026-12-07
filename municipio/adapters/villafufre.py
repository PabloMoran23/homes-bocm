"""Municipal planning inventory and shared Gestiona notice board reader."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class VillafufreAyuntamientoAdapter(AyuntamientoAdapter):
    BOARD_URL = "https://villafufre.sedelectronica.es/board/"
    PLANNING_DOCUMENTS = (
        ("https://www.villafufre.es/wp-content/uploads/2024/05/Memoria.pdf",
         "Delimitación de Suelo Urbano de Villafufre — Memoria"),
        ("https://www.villafufre.es/wp-content/uploads/2024/05/NORMATIVA.pdf",
         "Delimitación de Suelo Urbano de Villafufre — Normativa"),
    )

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "municipal_planning_documents"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = [
            {"id": f"villafufre-dsu-{index}", "municipio": "Villafufre",
             "codigo_ine": "39100", "titulo": title,
             "tipo": "instrumento de planeamiento urbanístico", "url": url,
             "source": "ayuntamiento", "origen": "inventario_documental_planeamiento",
             "publication_ready": False, "geometry_status": "unavailable"}
            for index, (url, title) in enumerate(self.PLANNING_DOCUMENTS, start=1)
        ]
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
