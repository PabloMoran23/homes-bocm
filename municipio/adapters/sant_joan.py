"""Official planning-document inventory for Sant Joan, Mallorca."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


PLANNING_URL = "https://ajsantjoan.net/en/node/2302"
ALLOWED_HOSTS = {"ajsantjoan.net", "drive.google.com"}


def parse_planning_inventory(document: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Return the official Normes Subsidiàries documents linked by the town.

    This feed is a document inventory, not a record of individual planning
    applications. No dates or geography are inferred from URLs or file names.
    """
    soup = BeautifulSoup(document, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for anchor in soup.select("a[href]"):
        title = " ".join(anchor.get_text(" ", strip=True).split())
        if not title:
            continue
        normalized = title.casefold()
        if not (
            normalized.startswith("normes subsidiàries sant joan")
            or normalized.startswith("prescripcions normes sant joan")
            or normalized.startswith("plànols d'ordenació")
            or normalized.startswith("mp de les ns de sant joan")
        ):
            continue
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
            continue
        key = "sant-joan-plan-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
        records.setdefault(key, {
            "id": key,
            "municipio": "Sant Joan",
            "codigo_ine": "07049",
            "titulo": title,
            "tipo": "documento de planeamiento urbanístico",
            "fecha": None,
            "fecha_publicacion": None,
            "url": page_url,
            "url_documento": url,
            "source": "ayuntamiento",
            "origen": "inventario_normes_subsidiaries",
            "publication_ready": False,
            "geometry_status": "No se publica geometría de proyectos en este inventario",
        })
    if not records:
        raise ValueError("La página oficial ya no muestra documentos de las Normes Subsidiàries")
    return list(records.values())


class SantJoanAyuntamientoAdapter(AyuntamientoAdapter):
    """Planning feed adapter; announcements use the shared Gestiona reader."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://ajsantjoan.net")

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        url = str(self.config.get("planning_url") or PLANNING_URL)
        response = requests.get(url, timeout=30, headers={"User-Agent": "homes-municipio-sant-joan/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != "ajsantjoan.net":
            raise ValueError("Unexpected redirect from Sant Joan planning inventory")
        rows = parse_planning_inventory(response.text, response.url)
        return {**self._write(out_jsonl, rows), "source": response.url}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
