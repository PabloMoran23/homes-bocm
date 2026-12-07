"""Official Mallén PGOU document inventory and shared Gestiona announcement feed."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://mallen.es/sede-electronica/pgou/"
OFFICIAL_HOST = "mallen.es"


def parse_projects(page: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Return the named PGOU documents exposed by the municipality's own index."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        if parsed.scheme != "https" or parsed.hostname != OFFICIAL_HOST:
            continue
        if not parsed.path.startswith("/wp-content/uploads/"):
            continue
        label = " ".join(anchor.get_text(" ", strip=True).split())
        filename = parsed.path.rsplit("/", 1)[-1]
        # Only links inside the PGOU page's planning-document index qualify.
        title = filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " ")
        title = " ".join(title.split())
        if not any(term in title.lower() for term in ("pgou", "modificacion")):
            continue
        doc_id = "mallen-proy-" + hashlib.sha256(href.encode("utf-8")).hexdigest()[:16]
        records.setdefault(doc_id, {
            "id": doc_id,
            "municipio": "Mallén",
            "codigo_ine": "50160",
            "titulo": title,
            "tipo": "documento de planeamiento urbanístico",
            "fase": None,
            "fecha": None,
            "url": page_url,
            "url_documento": href,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "nombre_enlace": label or None,
            "publication_ready": False,
            "geometry_status": "La página municipal publica documentos, no geometría de proyectos.",
        })
    if not records:
        raise ValueError("La página PGOU de Mallén no expone documentos oficiales verificables")
    return list(records.values())


class MallenAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://mallen.es")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(
            PLANNING_URL, timeout=30,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-mallen/1.0")},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != OFFICIAL_HOST:
            raise ValueError("Redirección inesperada en la página oficial del PGOU")
        rows = parse_projects(response.text, response.url)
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
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
