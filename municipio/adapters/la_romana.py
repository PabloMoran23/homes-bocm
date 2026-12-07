"""Official static planning-document inventory for La Romana, Alicante."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PLANNING_URL = "https://aytolaromana.es/aprobacion-municipio/"
SITE_HOST = "aytolaromana.es"


def parse_planning_inventory(page_html: str, page_url: str = PLANNING_URL) -> list[dict]:
    """Return the official Plan General dossier and its linked source files."""
    if urlparse(page_url).hostname != SITE_HOST:
        raise ValueError("Unexpected planning inventory host")
    soup = BeautifulSoup(page_html, "html.parser")
    heading = soup.find(string=lambda value: value and "Plan General" in value)
    if not heading:
        raise ValueError("Official Plan General heading not found")

    attachments: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != SITE_HOST:
            continue
        if "/wp-content/uploads/" not in parsed.path:
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            title = Path(parsed.path).name
        attachments.setdefault(target, {"titulo": title, "url": target})
    if not attachments:
        raise ValueError("Plan General page has no official attached documents")

    identity = hashlib.sha256(page_url.encode("utf-8")).hexdigest()[:20]
    return [{
        "id": f"la-romana-plan-{identity}",
        "municipio": "La Romana",
        "codigo_ine": "03114",
        "titulo": "Plan General de La Romana — dossier y Modificación Puntual 7",
        "tipo": "planeamiento_urbanistico",
        "url": page_url,
        "source": "ayuntamiento",
        "origen": "inventario_documental_plan_general",
        "documentos": list(attachments.values()),
        "publication_ready": False,
        "geometry_status": "unavailable",
    }]


class LaRomanaAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        url = str(self.config.get("planning_url") or PLANNING_URL)
        response = requests.get(
            url,
            timeout=30,
            headers={"User-Agent": str(self.config.get("user_agent") or "homes-municipio-la-romana/1.0")},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != SITE_HOST:
            raise ValueError("Unexpected planning inventory redirect")
        rows = parse_planning_inventory(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "official_current_plan_document_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True,
                "reason": "No se verificó un registro público fiable de licencias urbanísticas"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)
