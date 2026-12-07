"""Santa Oliva's official Gestiona notice board and municipal planning record."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter

URBANISM_URL = "https://www.santaoliva.cat/ca/tramits-i-serveis/serveis-municipals/serveis-tecnics-obres/"
POUM_URL = "https://seu-e.cat/documents/2029193/0/NORMATIVA+POUM.pdf/542ee2bb-049d-4405-9d20-821981aab4b9"
RPUC_URL = "https://dtes.gencat.cat/rpucportal/#/consulta/cerca"


class SantaOlivaAyuntamientoAdapter(AyuntamientoAdapter):
    """The notice board is read by ``municipio.gestiona_board`` (shared reader)."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://santaoliva.eadministracio.cat")

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    @staticmethod
    def planning_rows() -> list[dict[str, Any]]:
        key = "santa-oliva-poum-" + hashlib.sha256(POUM_URL.encode()).hexdigest()[:16]
        return [{
            "id": key,
            "municipio": "Santa Oliva",
            "codigo_ine": "43140",
            "titulo": "POUM Pla d'Ordenació Urbanística Municipal de Santa Oliva",
            "tipo": "planeamiento_urbanistico",
            "url": POUM_URL,
            "inventory_url": URBANISM_URL,
            "registro_url": RPUC_URL,
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal_vigente",
            "fecha": None,
            "fecha_publicacion": None,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se verificó geometría de proyectos en la fuente municipal.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, self.planning_rows()), "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True,
                "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
