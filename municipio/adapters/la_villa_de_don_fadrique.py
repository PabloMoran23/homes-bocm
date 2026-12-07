"""Fuentes municipales de La Villa de Don Fadrique."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

POM_URL = "https://www.villadonfadrique.com/index.php/urbanismo-obras-publicas-y-medio-ambiente/pom-y-convenios.html"
NNSS_DOCS = (
    "https://www.villadonfadrique.com/images/ayuntamiento/portaldetransparencia/normasurbanisticas/Documentacion.pdf",
    "https://www.villadonfadrique.com/images/ayuntamiento/portaldetransparencia/normasurbanisticas/Documentacion1.pdf",
    "https://www.villadonfadrique.com/images/ayuntamiento/portaldetransparencia/normasurbanisticas/Documentacion2.pdf",
    "https://www.villadonfadrique.com/images/ayuntamiento/portaldetransparencia/normasurbanisticas/MemoriaInformativa.pdf",
    "https://www.villadonfadrique.com/images/ayuntamiento/portaldetransparencia/normasurbanisticas/NormasUrbanisticasGenerales.pdf",
    "https://www.villadonfadrique.com/images/ayuntamiento/portaldetransparencia/normasurbanisticas/NormasUrbanisticasParticulares.pdf",
)


class LaVillaDeDonFadriqueAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.villadonfadrique.com")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona's shared reader preserves its session while clicking Mostrar más.
        # The municipality also exposes a separate pre-2016 static archive which
        # is not part of this current-board reader; retain partial-capture state.
        result = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        result.truncated = True
        return result

    def _projects(self, out_jsonl: Path) -> dict[str, Any]:
        req = Request(POM_URL, headers={"User-Agent": "homes-municipio-la-villa-de-don-fadrique/1.0"})
        with urlopen(req, timeout=30) as response:
            page = response.read(2_000_001)
            if len(page) > 2_000_000:
                raise ValueError("Municipal planning page exceeds response limit")
            text = page.decode(response.headers.get_content_charset() or "utf-8", "replace")
        if not all(name.rsplit("/", 1)[-1] in text for name in NNSS_DOCS):
            raise ValueError("Official POM page no longer exposes the verified NNSS documents")
        key = "la-villa-de-don-fadrique-plan-" + hashlib.sha256(POM_URL.encode()).hexdigest()[:16]
        row = {
            "id": key, "municipio": "La Villa de Don Fadrique", "codigo_ine": "45186",
            "titulo": "Normas Subsidiarias de Planeamiento Municipal (NNSS)",
            "tipo": "planeamiento general vigente", "url": POM_URL,
            "documentos": list(NNSS_DOCS), "source": "ayuntamiento",
            "origen": "planeamiento_municipal", "fecha": None,
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False, "geometry_status": "unavailable",
        }
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": POM_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
