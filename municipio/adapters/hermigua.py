"""Hermigua's official planning inventory; notices use the shared Gestiona reader."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://geobdp.grafcan.es/core/municipios/38021/"
_PUBLISHED = re.compile(r"(\d{2})/(\d{2})/(\d{4})")


def parse_planning_inventory(html: str, page_url: str = PLANNING_URL) -> list[dict]:
    """Parse the GRAFCAN municipal page, retaining every linked plan record."""
    soup = BeautifulSoup(html, "html.parser")
    host = urlparse(PLANNING_URL).netloc
    rows = {}
    for link in soup.select("a[href]"):
        href = urljoin(page_url, link["href"])
        match = re.fullmatch(r"/core/documentos/(\d+)\.html", urlparse(href).path)
        if not match or urlparse(href).netloc != host:
            continue
        title = link.get_text(" ", strip=True)
        if not title:
            continue
        record_id = match.group(1)
        published = _PUBLISHED.findall(title)
        publication_dates = [date(int(year), int(month), int(day)).isoformat() for day, month, year in published]
        publication_date = publication_dates[0] if publication_dates else None
        rows[record_id] = {
            "id": f"hermigua-plan-grafcan-{record_id}",
            "municipio": "Hermigua",
            "codigo_ine": "38021",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fecha": publication_date,
            "fecha_publicacion": publication_date,
            "fechas_publicacion": publication_dates,
            "url": href,
            "inventory_url": page_url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_grafcan",
            "grafcan_document_id": record_id,
            "publication_ready": False,
            "geometry_status": "El registro del plan no proporciona geometría en esta captura",
        }
    if not rows:
        raise ValueError("La página municipal de GRAFCAN no contiene instrumentos enlazados")
    return list(rows.values())


class HermiguaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://hermigua.sedelectronica.es")

    def backfill_proyectos(self, out_jsonl: Path):
        source = str(self.config.get("planning_url") or PLANNING_URL)
        response = requests.get(
            source,
            timeout=30,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-hermigua/1.0")},
        )
        response.raise_for_status()
        if urlparse(response.url).netloc != urlparse(source).netloc:
            raise ValueError("Redirección inesperada en el inventario municipal de GRAFCAN")
        rows = parse_planning_inventory(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": source, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path):
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público fiable de licencias"}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)
