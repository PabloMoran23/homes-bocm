"""Adapter for Hondón de los Frailes' public municipal notice board."""

from __future__ import annotations

import hashlib
import json
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = (
    "https://www.hondondelosfrailes.es/el-ayuntamiento/"
    "plan-general-estructural-de-hondon-de-los-frailes/"
)


def parse_planning_page(page: str) -> list[dict[str, Any]]:
    """Extract the published current PGE and its linked official documents."""
    soup = BeautifulSoup(page, "html.parser")
    plan_link = next(
        (
            a
            for a in soup.select("a[href]")
            if "informacion publica version final plan general estructural"
            in unicodedata.normalize(
                "NFD", a.get_text(" ", strip=True).lower()
            ).encode("ascii", "ignore").decode("ascii")
        ),
        None,
    )
    if plan_link is None:
        raise ValueError("Municipal planning page no longer identifies its final PGE")

    documents: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        href = anchor["href"].strip()
        parsed = urlparse(href)
        if (
            parsed.scheme != "https"
            or parsed.hostname != "www.hondondelosfrailes.es"
            or "/wp-content/uploads/" not in parsed.path
            or not parsed.path.lower().endswith(".pdf")
        ):
            continue
        documents.setdefault(
            href,
            {"titulo": anchor.get_text(" ", strip=True), "url": href},
        )
    if not documents:
        raise ValueError("Municipal planning page exposes no official PGE documents")

    identity = plan_link["href"].strip()
    return [
        {
            "id": "hondon-de-los-frailes-proy-"
            + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:16],
            "municipio": "Hondón de los Frailes",
            "codigo_ine": "03078",
            "titulo": "Plan General Estructural de Hondón de los Frailes (Versión Final)",
            "tipo": "plan_general_estructural",
            "fecha": None,
            "fecha_publicacion": None,
            "url": PLANNING_URL,
            "url_documento": identity,
            "documentos": list(documents.values()),
            "descripcion": "Versión final del Plan General Estructural, publicada en el D.O.G.V.",
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal_vigente",
            "publication_ready": False,
            "geometry_status": "No se verificó geometría asociada a este registro.",
            "lat": None,
            "lon": None,
            "geometry": None,
        }
    ]


class HondonDeLosFrailesAdapter(AyuntamientoAdapter):
    """Use the shared Gestiona reader for the municipality's complete board."""

    slug = "hondon-de-los-frailes"

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(
            PLANNING_URL,
            timeout=30,
            headers={"User-Agent": "homes-municipio-hondon-de-los-frailes/1.0"},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != "www.hondondelosfrailes.es":
            raise ValueError("Unexpected redirect from the municipal planning page")
        rows = parse_planning_page(response.text)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {
            "status": "ok",
            "rows": len(rows),
            "source": PLANNING_URL,
            "publication_ready": False,
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0}

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Return every public notice, retaining the source catalog metadata."""
        delay_s = float(self.config.get("request_delay_s", 0.4))
        return read_board(board_url, delay_s=delay_s)
