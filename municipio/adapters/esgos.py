"""Adapter for Esgos' official SIOTUGA planning record.

Notices are read by the shared Gestiona reader configured in the manifest.
"""
from __future__ import annotations

import json
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PLAN_FEED_URL = "https://siotuga.xunta.gal/siotuga/urb?lang=es_ES"
PLAN_URL = "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/ESGOS/documents/26716no000.pdf"
PLAN_INVENTORY_URL = "https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=32031"


class EsgosAyuntamientoAdapter(AyuntamientoAdapter):
    """Expose the verified current plan without inventing project geometry."""

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        # SIOTUGA's municipal inventory identifies this as Esgos' current
        # general plan. Verify the official feed before emitting its record.
        response = requests.get(
            PLAN_FEED_URL, timeout=30,
            headers={"User-Agent": "homes-municipio-esgos/1.0"},
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        municipality = None
        for tr in soup.select("tr"):
            cells = tr.find_all("td")
            if cells and cells[0].get_text(" ", strip=True) == "32031":
                municipality = [cell.get_text(" ", strip=True) for cell in cells]
                break
        if not municipality or "Esgos" not in municipality[1]:
            raise ValueError("SIOTUGA no devolvió el registro oficial de Esgos (32031)")
        if "2009-03-24" not in municipality:
            raise ValueError("La fecha del planeamiento SIOTUGA cambió; revisar el adaptador")
        row = {
            "id": "esgos-plan-general-2009",
            "municipio": "Esgos",
            "codigo_ine": "32031",
            "titulo": "Plan Xeral de Ordenación Municipal do Concello de Esgos — Aprobación definitiva",
            "tipo": "planeamiento_urbanistico",
            "fecha": "2009-03-24",
            "fecha_aprob": "2009-03-24",
            "url": PLAN_URL,
            "inventory_url": PLAN_INVENTORY_URL,
            "feed_url": PLAN_FEED_URL,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_siotu ga".replace(" ", ""),
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        return self._write(Path(out_jsonl), [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        result = self._write(Path(out_jsonl), [])
        result.update({"disabled": True, "reason": "No se verificó un registro público fiable de licencias"})
        return result

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
