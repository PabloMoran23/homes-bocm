"""Municipal adapter for Boborás, whose official notice board uses Gestiona."""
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

PXOM_URL = "https://boboras.gal/concello/pxom/"


class BoborasAyuntamientoAdapter(AyuntamientoAdapter):
    """Boborás notice-board reader and official PXOM inventory."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Kept for the common portal contract. anuncios_runner uses the shared
        # Gestiona reader because this municipality configures anuncios.enabled.
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))

    @staticmethod
    def parse_pxom(html: str, source_url: str = PXOM_URL) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        heading = next(
            (h.get_text(" ", strip=True) for h in soup.select("h1, h2, h3, h4, h5, h6")
             if "plan xeral de ordenación municipal de boborás" in h.get_text(" ", strip=True).lower()),
            None,
        )
        if not heading:
            raise ValueError("The official PXOM heading is missing")
        documents: dict[str, dict[str, str]] = {}
        for anchor in soup.select("a[href]"):
            target = urljoin(source_url, anchor["href"])
            parsed = urlparse(target)
            if parsed.hostname not in {"boboras.gal", "www.boboras.gal"} or not parsed.path.startswith("/archivos/"):
                continue
            target = "https://boboras.gal" + parsed.path
            title = anchor.get_text(" ", strip=True)
            documents.setdefault(target, {"titulo": title, "url": target})
        if not documents:
            raise ValueError("The official PXOM page exposes no municipal source documents")
        record_id = "boboras-pxom-" + hashlib.sha256(source_url.encode()).hexdigest()[:16]
        return [{
            "id": record_id,
            "municipio": "Boborás",
            "codigo_ine": "32013",
            "titulo": heading,
            "tipo": "PXOM",
            "fecha": None,
            "fecha_publicacion": None,
            "url": source_url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_municipal",
            "documentos": list(documents.values()),
            "publication_ready": False,
            "geometry_status": "No se verificó geometría asociada en el inventario municipal",
        }]

    @staticmethod
    def _write_rows(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PXOM_URL, timeout=30, headers={"User-Agent": "homes-municipio-boboras/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname not in {"boboras.gal", "www.boboras.gal"}:
            raise ValueError("Unexpected redirect while reading the official PXOM page")
        rows = self.parse_pxom(response.text, response.url)
        return {**self._write_rows(out_jsonl, rows), "source": PXOM_URL, "documents": len(rows[0]["documentos"])}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        result = self._write_empty(out_jsonl)
        return {**result, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
