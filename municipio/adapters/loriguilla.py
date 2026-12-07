"""Official planning-document inventory for Loriguilla."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PLANNING_URL = "https://www.loriguilla.com/texto-consolidado-planeamiento"
USER_AGENT = "homes-municipio-loriguilla/1.0"


def parse_planning_inventory(page: str, page_url: str = PLANNING_URL) -> list[dict]:
    """Return the consolidated PGOU inventory and every linked official PDF."""
    if urlparse(page_url).hostname not in {"www.loriguilla.com", "loriguilla.com"}:
        raise ValueError("Unexpected planning inventory host")
    soup = BeautifulSoup(page, "html.parser")
    heading = soup.find(string=lambda value: value and "Texto Consolidado Planeamiento" in value)
    if not heading:
        raise ValueError("Official planning inventory heading missing")

    documents: dict[str, dict[str, str]] = {}
    for link in soup.select("a[href]"):
        title = link.get_text(" ", strip=True)
        target = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(target)
        if (parsed.scheme != "https" or parsed.hostname not in {"www.loriguilla.com", "loriguilla.com"}
                or not parsed.path.startswith("/sites/default/files/media/document/")
                or not parsed.path.lower().endswith(".pdf")):
            continue
        canonical = f"https://{parsed.hostname}{parsed.path}"
        documents.setdefault(canonical, {"titulo": title, "url": canonical})
    if not documents:
        raise ValueError("No official planning documents found")

    identity = "\n".join(sorted(documents))
    record_id = "loriguilla-plan-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
    return [{
        "id": record_id,
        "municipio": "Loriguilla",
        "codigo_ine": "46148",
        "titulo": "Texto consolidado del planeamiento urbanístico de Loriguilla",
        "tipo": "planeamiento_urbanistico",
        "descripcion": "Inventario municipal del PGOU consolidado y sus documentos asociados.",
        "url": page_url,
        "documentos": list(documents.values()),
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_consolidado",
        "publication_ready": False,
        "geometry_status": "unavailable",
    }]


class LoriguillaAyuntamientoAdapter(AyuntamientoAdapter):
    def _fetch_planning(self) -> list[dict]:
        url = str(self.config.get("planning_url") or PLANNING_URL)
        response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname not in {"www.loriguilla.com", "loriguilla.com"}:
            raise ValueError("Unexpected redirect from planning inventory")
        return parse_planning_inventory(response.text, response.url)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        temp = output.with_suffix(output.suffix + ".tmp")
        temp.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        temp.replace(output)
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "current_consolidated_planning_document_inventory"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, self._fetch_planning())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
