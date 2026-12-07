"""Official notice boards and planning documents for Ogíjares."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://ayuntamientodeogijares.sedelectronica.es/transparency/ec8a3036-101c-4583-abd7-9e7f197c9dca/"
MAIN_BOARD = "https://ayuntamientodeogijares.sedelectronica.es/board/"
CULTURE_BOARD = "https://patronatoculturaogijares.sedelectronica.es/board/"
USER_AGENT = "homes-municipio-ogijares/1.0"


def parse_planning_inventory(page: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Return the published PGOM document list, retaining only official sede URLs."""
    soup = BeautifulSoup(page, "html.parser")
    documents: dict[str, dict[str, str]] = {}
    host = urlparse(page_url).hostname
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        label = anchor.get_text(" ", strip=True)
        parsed = urlparse(href)
        if parsed.hostname != host or "/preview-document/" not in parsed.path or not label:
            continue
        documents.setdefault(href, {"titulo": label, "url": href})
    if not documents:
        raise ValueError("No linked PGOM documents found in the official transparency inventory")
    return [{
        "id": "ogijares-pgom-" + hashlib.sha256(url.encode()).hexdigest()[:20],
        "municipio": "Ogíjares", "codigo_ine": "18145",
        "titulo": "Plan General de Ordenación Municipal de Ogíjares (PGOM)",
        "tipo": "planeamiento_urbanistico", "url": doc["url"],
        "documento_titulo": doc["titulo"], "inventory_url": page_url,
        "source": "ayuntamiento", "origen": "portal_transparencia_pgom",
        "publication_ready": False, "geometry_status": "unavailable",
    } for url, doc in documents.items()]


class OgijaresAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipality and its official culture board."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        urls = list(dict.fromkeys([board_url, *self.config.get("additional_board_urls", [CULTURE_BOARD])]))
        combined: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        failures: list[str] = []
        for url in urls:
            try:
                result = read_board(url, delay_s=float(self.config.get("request_delay_s", 0.4)),
                                    insecure_ssl=self.config.get("insecure_ssl") is True)
            except Exception as exc:
                failures.append(f"{url}: {type(exc).__name__}: {exc}")
                truncated = True
                continue
            clicks += result.clicks
            truncated = truncated or result.truncated
            for record in result.anuncios:
                # The shared reader prefixes a host+document identity; preserving it
                # keeps IDs stable and unique across the two official organizations.
                combined.setdefault(record["id"], record)
        if failures and not combined:
            raise RuntimeError("All official Ogíjares notice boards failed: " + "; ".join(failures))
        return BoardResult(board_url=board_url, anuncios=list(combined.values()),
                           clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(PLANNING_URL).hostname:
            raise ValueError("Unexpected planning inventory redirect")
        rows = parse_planning_inventory(response.text, response.url)
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
