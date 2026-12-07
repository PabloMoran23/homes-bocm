"""Official Ajofrín municipal planning inventory and POM documents."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


POM_URL = "https://ajofrin.es/pom/"
MUNICIPAL_HOST = "ajofrin.es"


def parse_pom_page(page: str, url: str = POM_URL) -> dict:
    """Return the published Ajofrín POM and its linked plan documents.

    The page explicitly says the POM was approved in 2014, but supplies no
    approval day. The year is preserved as text rather than converted to a date.
    """
    parsed_url = urlparse(url)
    if parsed_url.scheme != "https" or parsed_url.hostname != MUNICIPAL_HOST:
        raise ValueError("Unexpected Ajofrín POM source URL")

    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    marker = "El Plan de Ordenación Municipal de Ajofrín fue aprobado en 2014."
    if marker.lower() not in text.lower():
        raise ValueError("Ajofrín POM approval statement not found")

    documents = {}
    for anchor in soup.select("a[href]"):
        href = anchor.get("href", "").strip()
        target = urlparse(href)
        if target.scheme != "https" or target.hostname != MUNICIPAL_HOST:
            continue
        if not target.path.lower().endswith(".pdf") or "/wp-content/uploads/" not in target.path:
            continue
        canonical = target._replace(query="", fragment="").geturl()
        name = target.path.rsplit("/", 1)[-1].removesuffix(".pdf")
        documents.setdefault(canonical, {"titulo": name.replace("-", " ").replace("_", " "), "url": canonical})
    if not documents:
        raise ValueError("Ajofrín POM page has no official linked PDF documents")

    identity = hashlib.sha256(POM_URL.encode("utf-8")).hexdigest()[:16]
    return {
        "id": f"ajofrin-pom-{identity}",
        "municipio": "Ajofrín",
        "codigo_ine": "45001",
        "titulo": "Plan de Ordenación Municipal de Ajofrín",
        "tipo": "planeamiento_urbanistico",
        "fecha": None,
        "fecha_aprob": None,
        "fecha_aprobacion_texto": "2014",
        "url": POM_URL,
        "source": "ayuntamiento",
        "origen": "planeamiento_municipal_publicado",
        "descripcion": marker,
        "documentos": list(documents.values()),
        "publication_ready": False,
        "geometry_status": "El inventario publicado no proporciona geometría de proyectos.",
    }


def _write(path: Path, rows: list[dict]) -> dict:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    return {"status": "ok", "rows": len(rows), "publication_ready": False}


class AjofrinAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(
            POM_URL,
            timeout=30,
            headers={"User-Agent": "homes-municipio-ajofrin/1.0"},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != MUNICIPAL_HOST:
            raise ValueError("Unexpected redirect while reading Ajofrín POM page")
        return _write(Path(out_jsonl), [parse_pom_page(response.text, response.url)])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return _write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
