"""Official San Martín del Tesorillo PBOM publication snapshot."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


class SanMartinDelTesorilloAdapter(AyuntamientoAdapter):
    PLANNING_URL = "https://www.dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/san-martin-del-tesorillo/pbom/"
    MUNICIPAL_HOST = "www.dipucadiz.es"
    TITLE = "Plan Básico de Ordenación Municipal de San Martín del Tesorillo"

    @classmethod
    def parse_planning(cls, page: str, source_url: str | None = None) -> list[dict]:
        source_url = source_url or cls.PLANNING_URL
        soup = BeautifulSoup(page, "html.parser")
        body = soup.get_text(" ", strip=True)
        if "San Martín del Tesorillo" not in body or "PBOM" not in body:
            raise ValueError("La página no confirma el portal municipal PBOM")
        docs = {}
        for a in soup.select("a[href]"):
            href = urljoin(source_url, a["href"])
            parsed = urlparse(href)
            if parsed.hostname != cls.MUNICIPAL_HOST or "/san-martin-del-tesorillo/documentos/" not in parsed.path:
                continue
            docs.setdefault(href.split("#", 1)[0], {"titulo": a.get_text(" ", strip=True) or Path(parsed.path).name, "url": href})
        if not docs:
            raise ValueError("El portal PBOM no expone documentos municipales")
        identity = hashlib.sha256(source_url.encode()).hexdigest()[:20]
        return [{"id": f"tesorillo-pbom-{identity}", "municipio": "San Martín del Tesorillo",
                 "titulo": cls.TITLE, "tipo": "planeamiento_urbanistico", "url": source_url,
                 "source": "diputacion_cadiz_pbom", "origen": "portal_documental_pbom",
                 "documentos": list(docs.values()), "fecha": None, "fecha_publicacion": None,
                 "fecha_acuerdo": None, "lat": None, "lon": None, "geometry": None,
                 "publication_ready": False, "geometry_status": "unavailable"}]

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(self.PLANNING_URL, timeout=40, headers={"User-Agent": "homes-municipio-san-martin-del-tesorillo/1.0"})
        response.raise_for_status()
        return self._write(out_jsonl, self.parse_planning(response.text))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
