"""Official Toén PXOM inventory; notices are read by the shared Gestiona reader."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PXOM_URL = "https://toen.gal/es/pxom/"
USER_AGENT = "homes-municipio-toen/1.0"


def parse_inventory(markup: str, page_url: str = PXOM_URL) -> list[dict]:
    """Return the published PXOM record and its linked official documents."""
    soup = BeautifulSoup(markup, "html.parser")
    documents: dict[str, dict[str, str]] = {}
    pending_title: str | None = None
    for node in soup.select("td.menus, a[href]"):
        if node.name == "td":
            pending_title = node.get_text(" ", strip=True)
            continue
        if not pending_title or "descargar" not in node.get_text(" ", strip=True).lower():
            continue
        title = pending_title
        url = urljoin(page_url, node.get("href", ""))
        parsed = urlparse(url)
        pending_title = None
        if parsed.hostname not in {"toen.gal", "toen.es"}:
            continue
        if not parsed.path.startswith("/archivos/") or not parsed.path.lower().endswith(".pdf"):
            continue
        canonical = parsed._replace(scheme="https", fragment="").geturl()
        documents.setdefault(canonical, {"titulo": title, "url": canonical})
    if not documents:
        raise ValueError("No official PXOM documents found on the municipal inventory")
    source_key = hashlib.sha256(PXOM_URL.encode()).hexdigest()[:16]
    return [{
        "id": f"toen-pxom-{source_key}",
        "municipio": "Toén",
        "codigo_ine": "32081",
        "titulo": "Plan Xeral de Ordenación Municipal de Toén (PXOM)",
        "tipo": "planeamiento_urbanistico",
        "fecha_aprob": "2003-06-30",
        "url": PXOM_URL,
        "source": "ayuntamiento",
        "origen": "inventario_municipal_pxom",
        "documentos": list(documents.values()),
        "publication_ready": False,
        "geometry_status": "unavailable",
    }]


class ToenAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PXOM_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "toen.gal":
            raise ValueError("Unexpected redirect while reading the official PXOM inventory")
        rows = parse_inventory(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "documents": sum(len(row["documentos"]) for row in rows)}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
