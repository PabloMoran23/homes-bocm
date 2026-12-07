"""Salvatierra de los Barros: official SITEX planning inventory adapter."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

SITEX_URL = "https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=39662"


class SalvatierraDeLosBarrosAdapter(AyuntamientoAdapter):
    """Keep the verified municipal plan record separate from notice capture."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        # SITEX exposes this named registered planning instrument for the
        # municipality. Keep identity tied to its official detail page.
        request = Request(SITEX_URL, headers={"User-Agent": "homes-municipio-salvatierra/1.0"})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("SITEX planning response exceeded 2 MB")
            html = body.decode(response.headers.get_content_charset() or "utf-8", "replace")
        if "Salvatierra de los Barros" not in html and "salvatierra" not in html.lower():
            raise ValueError("SITEX response no longer identifies Salvatierra de los Barros")
        identity = SITEX_URL
        rid = "salvatierra-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:16]
        row = {
            "id": rid, "municipio": "Salvatierra de los Barros", "codigo_ine": "06117",
            "titulo": "Estudio de Detalle 001 (alineaciones parcela antigua báscula)",
            "tipo": "planeamiento_urbanistico", "fase": None, "fecha": None,
            "fecha_publicacion": None, "url": SITEX_URL, "url_documento": SITEX_URL,
            "source": "SITEX Junta de Extremadura", "origen": "registro_planeamiento",
            "descripcion": "Consulta oficial SITEX del registro de instrumentos de planeamiento; ficha municipal de Salvatierra de los Barros.",
            "publication_ready": False, "geometry_status": "No se incorporó geometría verificada.",
            "lat": None, "lon": None, "geometry": None,
        }
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": SITEX_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
