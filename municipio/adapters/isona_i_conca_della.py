"""Official planning references and disabled legacy feeds for Isona i Conca Dellà."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter

POUM_PAGE = "https://www.isonaiconcadella.cat/informacio-urbanistica/poum"
PLANNING_VIEWER = "https://oden.diputaciolleida.cat/sitmun/inicio.jsp?app=10&lang=ca&ine=25115&user=publicpoum&password=public"


class IsonaIConcaDellaAdapter(AyuntamientoAdapter):
    """The notice board is Gestiona and is read by the shared board reader."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://isona.eadministracio.cat")

    @staticmethod
    def planning_rows() -> list[dict[str, Any]]:
        # The town's official POUM page exposes the municipal plan and the
        # Diputació's dedicated public planning viewer. No plan dates or geometry
        # are asserted here because the council page supplies neither.
        identity = "isona-i-conca-della|poum|25115"
        return [{
            "id": "isona-poum-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
            "municipio": "Isona i Conca Dellà",
            "codigo_ine": "25115",
            "titulo": "Pla d'Ordenació Urbanística Municipal (POUM)",
            "tipo": "POUM",
            "fase": None,
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_aprob": None,
            "url": POUM_PAGE,
            "url_documento": PLANNING_VIEWER,
            "source": "ayuntamiento",
            "origen": "planejament_municipal",
            "descripcion": "La pàgina municipal identifica el POUM i enllaça al visor públic de planejament urbanístic de la Diputació de Lleida.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El visor publicat no ha estat convertit en geometria d'expedient verificable.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self.planning_rows()
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": POUM_PAGE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No separate public licence register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
