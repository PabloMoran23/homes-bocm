"""Official Leiro planning record and empty public licence output."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_PAGE = "https://axenciaurbanistica.xunta.gal/gl/leiro"
PLAN_PDF = "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/LEIRO/documents/27646no000.pdf"


class LeiroAyuntamientoAdapter(AyuntamientoAdapter):
    @staticmethod
    def parse_planning_page(page: str) -> list[dict]:
        text = " ".join(BeautifulSoup(page, "html.parser").stripped_strings)
        if "PXOM" not in text or "25/06/2012" not in text or "LEIRO" not in text:
            raise ValueError("APLU page no longer confirms Leiro's approved PXOM")
        key = "leiro-pxom-" + hashlib.sha256(PLAN_PDF.encode()).hexdigest()[:16]
        return [{
            "id": key, "municipio": "Leiro", "codigo_ine": "32040",
            "titulo": "Plan Xeral de Ordenación Municipal de Leiro (PXOM)",
            "tipo": "PXOM", "fase": "aprobación definitiva",
            "fecha": None, "fecha_aprob": "2012-06-25", "fecha_publicacion": None,
            "url": PLANNING_PAGE, "url_documento": PLAN_PDF,
            "source": "Xunta de Galicia", "origen": "planeamento_municipal_aprobado",
            "publication_ready": False, "geometry_status": "No se obtuvo geometría del feed",
        }]

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        request = Request(PLANNING_PAGE, headers={"User-Agent": "homes-municipio-leiro/1.0"})
        with urlopen(request, timeout=30) as response:
            if response.status != 200 or response.geturl() != PLANNING_PAGE:
                raise ValueError("Unexpected APLU response")
            html = response.read(2_000_001)
        if len(html) > 2_000_000:
            raise ValueError("APLU page exceeds response limit")
        return self._write(out_jsonl, self.parse_planning_page(html.decode("utf-8", "replace")))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        result = self._write(out_jsonl, [])
        return {**result, "status": "disabled", "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
