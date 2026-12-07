"""Fuentes oficiales de planeamiento municipal de Ezcaray."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://www.ezcaray.org/gestion-municipal-normas-subsidiarias-de-planeamiento/"


class EzcarayAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.ezcaray.org")

    @staticmethod
    def parse_projects(page: str) -> list[dict[str, Any]]:
        """Representa el Plan General Municipal anunciado como en tramitación.

        Los documentos enlazados en la misma página son normativa e inventario
        documental, no expedientes individuales; no se convierten en proyectos.
        """
        text = " ".join(page.replace("&nbsp;", " ").split())
        if "Plan General Municipal" not in text or "fase de tramitación" not in text:
            raise ValueError("La página oficial ya no acredita el PGM en tramitación")
        identity = "26061|pgm-en-tramitacion"
        return [{
            "id": "ezcaray-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
            "municipio": "Ezcaray",
            "codigo_ine": "26061",
            "titulo": "Plan General Municipal de Ezcaray",
            "tipo": "Plan General Municipal",
            "fase": "tramitación",
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_acuerdo": None,
            "fecha_aprob": None,
            "url": PLANNING_URL,
            "url_documento": None,
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal",
            "descripcion": "El Ayuntamiento indica que el Plan General Municipal está en fase de tramitación. La página también ofrece la normativa urbanística vigente y sus documentos.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "La fuente municipal no aporta geometría de proyectos.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-ezcaray/1.0")})
        with urlopen(request, timeout=30) as response:
            body = response.read(3_000_001)
        if len(body) > 3_000_000:
            raise ValueError("Página de planeamiento de Ezcaray supera el límite de lectura")
        rows = self.parse_projects(body.decode("utf-8", "replace"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
