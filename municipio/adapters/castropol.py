"""Official Castropol planning-document inventory."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PLAN_URL = "https://www.castropol.es/plan-general-de-urbanismo"
CATALOG_URL = "https://www.castropol.es/catalogourbanisticocastropol"
OFFICIAL_HOST = "www.castropol.es"
SOURCES = ((PLAN_URL, "Plan General de Urbanismo", "plan_general"),
           (CATALOG_URL, "Catálogo Urbanístico de Castropol", "catalogo_urbanistico"))


def parse_documents(page: str, source_url: str) -> list[dict[str, str]]:
    """Return official document links exposed by a planning page."""
    soup = BeautifulSoup(page, "html.parser")
    documents: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        href = anchor.get("href", "").strip()
        target = urljoin(source_url, href)
        parsed = urlparse(target)
        path = parsed.path.lower()
        is_document = (
            path.endswith((".pdf", ".doc", ".docx", ".odt", ".zip"))
            or "/documents/" in path
            or "/document_library/" in path
            or "download" in parsed.query.lower()
        )
        if parsed.scheme != "https" or parsed.hostname != OFFICIAL_HOST or not is_document:
            continue
        documents.setdefault(target, {
            "titulo": anchor.get_text(" ", strip=True) or target.rsplit("/", 1)[-1],
            "url": target,
        })
    return list(documents.values())


def parse_inventory(page: str, source_url: str, title: str, kind: str) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    headings = [h.get_text(" ", strip=True) for h in soup.select("h1, h2") if h.get_text(" ", strip=True)]
    if not headings:
        raise ValueError(f"No planning heading exposed at {source_url}")
    documents = parse_documents(page, source_url)
    if not documents:
        raise ValueError(f"No official planning documents exposed at {source_url}")
    identity = f"{kind}|{source_url}"
    return {
        "id": "castropol-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
        "municipio": "Castropol",
        "codigo_ine": "33017",
        "titulo": title,
        "tipo": kind,
        "url": source_url,
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_municipal",
        "descripcion": headings[0],
        "documentos": documents,
        "fecha": None,
        "fecha_publicacion": None,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría asociada a estos documentos.",
    }


class CastropolAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.castropol.es")

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        rows = []
        for source_url, title, kind in SOURCES:
            response = requests.get(
                source_url,
                timeout=45,
                headers={"User-Agent": self.config.get("user_agent", "homes-municipio-castropol/1.0")},
            )
            response.raise_for_status()
            if urlparse(response.url).hostname != OFFICIAL_HOST:
                raise ValueError(f"Unexpected planning redirect: {response.url}")
            rows.append(parse_inventory(response.text, source_url, title, kind))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": [url for url, _, _ in SOURCES],
                "publication_ready": False, "coverage": "municipal_planning_document_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable public register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
