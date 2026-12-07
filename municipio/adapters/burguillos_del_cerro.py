"""SITEX planning records for Burguillos del Cerro; notice capture uses Gestiona."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

BOARD = "https://burguillosdelcerro.sedelectronica.es/board/"
PLANNING_URLS = (
    "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/35709",
    "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/38954",
)


def parse_planning_page(page: str, url: str) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    # SITEX exposes the document title in the page heading and its official
    # download link as /SITEX/ptofiguras/downloaddocumento/<id>.
    heading = next((h for h in soup.find_all(["h1", "h2"])
                    if h.get_text(" ", strip=True).casefold() not in {"cargando...", "aviso legal", "protección de datos"}), None)
    title = heading.get_text(" ", strip=True) if heading else "Planeamiento municipal"
    files = [urljoin(url, a["href"]) for a in soup.select('a[href*="/ptofiguras/downloaddocumento/"]')]
    if not files:
        raise ValueError(f"SITEX record exposes no planning document: {url}")
    return [{
        "id": "burguillos-del-cerro-sitex-" + hashlib.sha256(file_url.encode()).hexdigest()[:20],
        "municipio": "Burguillos del Cerro",
        "codigo_ine": "06022",
        "titulo": title,
        "tipo": "instrumento de planeamiento urbanístico",
        "url": file_url,
        "inventory_url": url,
        "source": "SITEX Junta de Extremadura",
        "origen": "registro_planeamiento",
        "descripcion": text[:1200],
        "publication_ready": False,
        "geometry_status": "unavailable",
    } for file_url in files]


class BurguillosDelCerroAdapter(AyuntamientoAdapter):
    def _planning_records(self) -> list[dict]:
        records: dict[str, dict] = {}
        for url in self.config.get("planning_urls", PLANNING_URLS):
            response = requests.get(url, timeout=30, headers={"User-Agent": "homes-municipio-burguillos-del-cerro/1.0"})
            response.raise_for_status()
            if response.url != url:
                raise ValueError(f"Unexpected SITEX redirect: {response.url}")
            for record in parse_planning_page(response.text, url):
                records.setdefault(record["id"], record)
        if not records:
            raise ValueError("SITEX returned no planning records")
        return list(records.values())

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        rows = self._planning_records()
        out = Path(out_jsonl)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "municipal_planning_register"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
