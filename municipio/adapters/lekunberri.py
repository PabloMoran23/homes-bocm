"""Adapter shell for Lekunberri; announcements use the shared Gestiona reader."""
from __future__ import annotations

import json
import hashlib
import urllib.request
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter

SIUN_BASE = "https://administracionelectronica.navarra.es/SIUN_Consulta/api/"
SIUN_LIST = SIUN_BASE + "Instrumentos/PG/municipio/false"
MUNICIPALITY = "LEKUNBERRI"


class LekunberriAyuntamientoAdapter(AyuntamientoAdapter):
    """The municipal notice board is Gestiona and needs no custom parser."""

    def _empty(self, path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No se verificó un registro municipal público de licencias.")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def parse_projects(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        matches = [row for row in rows if str(row.get("municipio", "")).upper().startswith(MUNICIPALITY)]
        if not matches:
            raise ValueError("SIUN no devolvió el planeamiento vigente de Lekunberri")
        if len(matches) != 1:
            raise ValueError("SIUN devolvió varios registros de planeamiento para Lekunberri")
        plan = matches[0]
        ident = plan.get("idInstrumento")
        date = str(plan.get("fechaDefinitiva") or "")[:10] or None
        return [{
            "id": "lekunberri-siun-" + hashlib.sha256(str(ident).encode()).hexdigest()[:16],
            "municipio": "Lekunberri", "codigo_ine": "31908",
            "titulo": "Plan General Municipal de Lekunberri",
            "tipo": plan.get("tipoInstrumento") or "Plan General Municipal",
            "fase": "vigente",
            "fecha": date, "fecha_aprob": date, "fecha_publicacion": None,
            "url": "https://administracionelectronica.navarra.es/SIUN_Consulta/#/instrumentos/PG",
            "url_detalle": "https://administracionelectronica.navarra.es/SIUN_Consulta/#/instrumento/" + str(ident),
            "source": "Gobierno de Navarra SIUN", "origen": "planeamiento_municipal_vigente",
            "siun_id": ident, "lat": None, "lon": None, "geometry": None,
            "geometry_status": "SIUN enlaza planos y documentos, pero este registro no aporta geometría descargable en el formato de captura.",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = urllib.request.Request(SIUN_LIST, headers={"User-Agent": "homes-municipio-lekunberri/1.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = response.read(2_000_001)
        if len(payload) > 2_000_000:
            raise ValueError("La lista SIUN supera el límite de respuesta configurado")
        rows = self.parse_projects(json.loads(payload.decode("utf-8-sig")))
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SIUN_LIST, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

