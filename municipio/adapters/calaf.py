"""Calaf's official planning reference and Gestiona notice board configuration."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_PAGE = "https://www.calaf.cat/ajuntament/plans-campanyes-i-programes/planejament-urbanistic-poum.html?lang=ca"
RPUC_BASE = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/"
INE = "08031"


def parse_planning_page(page_html: str, page_url: str = PLANNING_PAGE) -> list[dict]:
    """Return the municipality's explicit link to its official RPUC records."""
    soup = BeautifulSoup(page_html, "html.parser")
    target = None
    for link in soup.find_all("a", href=True):
        href = urljoin(page_url, link["href"])
        parsed = urlparse(href)
        query = parse_qs(parsed.query)
        if (
            parsed.hostname in {"dtes.gencat.cat", "planejamenturbanisme.territori.gencat.cat"}
            and "rpucportal" in parsed.path.lower()
            and query.get("municipiSel") == [INE]
        ):
            target = href
            break
    if not target:
        raise ValueError("Calaf's official page no longer links its RPUC query for INE 08031")

    title = "Planejament urbanístic vigent de Calaf (RPUC)"
    identity = hashlib.sha256(target.encode("utf-8")).hexdigest()[:16]
    return [{
        "id": f"calaf-proy-rpuc-{identity}",
        "municipio": "Calaf",
        "codigo_ine": INE,
        "titulo": title,
        "tipo": "planeamiento urbanístico vigente",
        "url": page_url,
        "url_documento": target,
        "source": "ayuntamiento",
        "origen": "RPUC",
        "fecha": None,
        "fecha_publicacion": None,
        "fecha_aprob": None,
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se ha verificado geometría del expediente en esta captura",
    }]


class CalafAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://calaf.eadministracio.cat")

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(
            self.config.get("planning_url", PLANNING_PAGE), timeout=30,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-calaf/1.0")},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != "www.calaf.cat":
            raise ValueError("Unexpected redirect from Calaf's official planning page")
        rows = parse_planning_page(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": response.url, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
