"""Verified official planning record for Benimodo; announcements use Gestiona's shared reader."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

SOURCE = "https://transparencia.benimodo.es/urbanisme/"
PLAN_DOCUMENT = "https://transparencia.benimodo.es/download/245/normes-urbanistiques/1537/normas-urbanisticas.pdf"


class BenimodoAyuntamientoAdapter(AyuntamientoAdapter):
    """Exposes the verified municipal PGOU document in the normal projects output."""

    def parse_projects(self, html: str) -> list[dict]:
        # Fail closed if the linked official source no longer identifies its
        # urbanism catalogue; do not generate records from generic navigation.
        if "Urbanisme" not in html and "Urbanismo" not in html:
            raise ValueError("Benimodo transparency urbanism catalogue is not present")
        if "Pla General de Ordenació Urbana" not in html:
            raise ValueError("Benimodo PGOU category is not present in the official catalogue")
        return [{
            "id": "benimodo-plan-46063-pgou-2006",
            "municipio": "Benimodo",
            "codigo_ine": "46063",
            "titulo": "Pla General de Ordenació Urbana de Benimodo",
            "tipo": "PGOU",
            "fase": "planeamiento vigente según MIVAU",
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_aprob": None,
            "url": SOURCE,
            "url_documento": PLAN_DOCUMENT,
            "source": "ayuntamiento",
            "origen": "portal_transparencia_urbanisme",
            "descripcion": "Documento de normas urbanísticas del PGOU municipal. MIVAU registra Plan General de 2006 para INE 46063.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "No se publica geometría ni coordenadas en este registro.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        request = Request(SOURCE, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-benimodo/1.0")})
        with urlopen(request, timeout=30) as response:
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("Benimodo planning catalogue response exceeds 2 MB")
            page = raw.decode(response.headers.get_content_charset() or "utf-8")
            final_url = response.geturl()
        if final_url != SOURCE:
            raise ValueError(f"Unexpected redirect from official planning catalogue: {final_url}")
        rows = self.parse_projects(page)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SOURCE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
