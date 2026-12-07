"""Official Campanet planning inventory and adapter shell for shared ingestion."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://ajcampanet.net/ca/arees-municipals/urbanisme"
_PLANNING_TITLE = re.compile(r"normes subsidi|\bnnss\b|\bns\b|planejament|catàleg de patrimoni|sol rústic|sòl urbà", re.I)


def parse_planning_inventory(page: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Return official plan documents listed by Campanet's Urbanisme section."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for heading in soup.select("section.multimedia--documents h3"):
        card = heading.find_parent("div", class_=re.compile(r"px-4"))
        if card is None:
            card = heading.parent
        link = card.select_one("a[download][href]")
        title = " ".join(heading.get_text(" ", strip=True).split())
        target = urljoin(page_url, link.get("href", "")) if link else ""
        if not title or not _PLANNING_TITLE.search(title):
            continue
        if urlparse(target).scheme != "https" or urlparse(target).hostname != "ajcampanet.net":
            continue
        record_id = "campanet-plan-" + hashlib.sha256(target.encode("utf-8")).hexdigest()[:16]
        date_match = re.search(r"(?<!\d)(\d{2})/(\d{2})/(\d{4})(?!\d)", card.get_text(" ", strip=True))
        document_date = None
        if date_match:
            day, month, year = (int(value) for value in date_match.groups())
            try:
                document_date = date(year, month, day).isoformat()
            except ValueError:
                pass
        records.setdefault(record_id, {
            "id": record_id,
            "municipio": "Campanet",
            "codigo_ine": "07012",
            "titulo": title,
            "tipo": "documento oficial de planeamiento",
            "fecha": None,
            "fecha_documento": document_date,
            "url": page_url,
            "url_documento": target,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "publication_ready": False,
            "geometry_status": "No se publica geometría asociada en este inventario",
        })
    if not records:
        raise ValueError("La página oficial de Urbanisme no expone documentos de planeamiento reconocibles")
    return list(records.values())


class CampanetAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://campanet.sedelectronica.es")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": "homes-municipio-campanet/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != "ajcampanet.net":
            raise ValueError("Redirección inesperada en el inventario de planeamiento")
        rows = parse_planning_inventory(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
