"""Mondoñedo official planning record and Gestiona notice board configuration."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import requests

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = (
    "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/"
    "MONDONEDO/documents/28005no001.pdf"
)
PLANNING_TITLE = "Plan xeral de ordenación municipal de Mondoñedo (PXOM)"


class MondonedoAyuntamientoAdapter(AyuntamientoAdapter):
    """Expose the verified official PXOM and no unverified licence records."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://mondonedo.sedelectronica.gal")

    @staticmethod
    def planning_record() -> dict[str, Any]:
        identity = "RPG/00034/2017"
        return {
            "id": "mondonedo-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
            "municipio": "Mondoñedo",
            "codigo_ine": "27030",
            "provincia": "Lugo",
            "titulo": PLANNING_TITLE,
            "tipo": "Plan xeral de ordenación municipal",
            "fase": "aprobación definitiva",
            "fecha": None,
            "fecha_aprob": "2016-06-13",
            "fecha_publicacion": "2016-10-06",
            "expediente": identity,
            "url": PLANNING_URL,
            "url_documento": PLANNING_URL,
            "source": "Xunta de Galicia — SIOTUGA",
            "origen": "rexistro_oficial_planeamento_urbanistico",
            "publication_ready": False,
            "geometry_status": "No se verificó geometría asociada a este registro",
            "lat": None,
            "lon": None,
            "geometry": None,
        }

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        url = str(self.config.get("planning_url") or PLANNING_URL)
        response = requests.get(
            url,
            timeout=30,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-mondonedo/1.0")},
        )
        response.raise_for_status()
        if not response.content.startswith(b"%PDF-"):
            raise ValueError("SIOTUGA planning source is no longer the expected PDF")
        return {**self._write(out_jsonl, [self.planning_record()]), "source": url}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "status": "disabled", "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
