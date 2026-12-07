"""Official Chucena planning document inventory.

Public notices are served by Chucena's Gestiona sede and use the shared reader
in ``municipio.gestiona_board``. This adapter captures the current plan PDF
linked from the municipality's transparency portal.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PLANNING_PAGE = (
    "https://www.chucena.es/es/gobierno-abierto/portal-transparencia/"
    "resultados-de-transparencia/Esta-publicado-el-Plan-General-de-"
    "Ordenacion-Urbana-PGOU-y-los-mapas-y-planos-que-lo-detallan.-00043/"
)
URBANISM_PAGE = "https://www.chucena.es/es/servicios/urbanismo/"
OFFICIAL_HOST = "www.chucena.es"


def parse_planning_inventory(page_html: str, page_url: str = PLANNING_PAGE) -> list[dict]:
    """Return the officially linked current plan, without inferred dates/geometry."""
    if urlparse(page_url).hostname != OFFICIAL_HOST:
        raise ValueError("Unexpected Chucena planning page host")
    soup = BeautifulSoup(page_html, "html.parser")
    records: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        if (
            "PGOU_ADAPTACION" not in title.upper()
            or parsed.hostname != OFFICIAL_HOST
            or not parsed.path.lower().endswith(".pdf")
        ):
            continue
        key = "chucena-plan-" + hashlib.sha256(href.encode("utf-8")).hexdigest()[:16]
        records[key] = {
            "id": key,
            "municipio": "Chucena",
            "codigo_ine": "21030",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fase": "plan general publicado",
            "fecha": None,
            "fecha_publicacion": None,
            "url": page_url,
            "url_documento": href,
            "source": "ayuntamiento",
            "origen": "portal_transparencia_planeamiento",
            "publication_ready": False,
            "geometry_status": "No se ha verificado geometría vinculada al documento",
        }
    if not records:
        raise ValueError("Official Chucena transparency page no longer links the PGOU PDF")
    return list(records.values())


class ChucenaAyuntamientoAdapter(AyuntamientoAdapter):
    """Scrape the official linked plan while leaving notices to Gestiona."""

    def backfill_proyectos(self, out_jsonl: Path):
        response = requests.get(
            PLANNING_PAGE,
            timeout=30,
            headers={"User-Agent": "homes-municipio-chucena/1.0"},
            verify=self.config.get("verify_ssl", True),
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != OFFICIAL_HOST:
            raise ValueError("Unexpected redirect from official Chucena planning page")
        rows = parse_planning_inventory(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {
            "status": "ok",
            "rows": len(rows),
            "source": PLANNING_PAGE,
            "publication_ready": False,
            "coverage": "current_plan_document_inventory",
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
