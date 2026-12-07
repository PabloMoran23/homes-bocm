"""Official Alcoletge urban-planning inventory and shared Gestiona notices."""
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

PROJECTS_URL = "https://www.alcoletge.cat/ajuntament/informacio-urbanistica/expedients-urbanistics"
EDICTES_URL = "https://www.alcoletge.cat/ajuntament/edictes"


class AlcoletgeAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the municipality's published urban-planning expediente inventory."""

    @staticmethod
    def parse_edictes(page: str, page_url: str = EDICTES_URL) -> list[dict[str, Any]]:
        """Parse all linked documents on the official municipal edict archive."""
        soup = BeautifulSoup(page, "html.parser")
        rows: dict[str, dict[str, Any]] = {}
        for anchor in soup.select("#content-core a[href]"):
            title = anchor.get_text(" ", strip=True)
            url = urljoin(page_url.rstrip("/") + "/", anchor["href"].split("#", 1)[0])
            path = urlparse(url).path.lower()
            if not title or urlparse(url).hostname != "www.alcoletge.cat":
                continue
            if not path.startswith("/ajuntament/edictes/") or not path.endswith((".pdf", ".pdf/view")):
                continue
            rows[url] = {
                "id": "alcoletge-edictes-" + hashlib.sha256(url.encode()).hexdigest()[:20],
                "fuente": "alcoletge_edictes",
                "sede": "www.alcoletge.cat",
                "titulo": title,
                "url": url,
                "url_fuente": page_url,
                "categoria": "Edicte municipal",
            }
        return list(rows.values())

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union current Gestiona notices and every document in the official Edictes archive."""
        current = read_board(board_url)
        try:
            response = requests.get(EDICTES_URL, timeout=30, headers={"User-Agent": "homes-municipio-alcoletge/1.0"})
            response.raise_for_status()
            archive = self.parse_edictes(response.text)
            if not archive:
                return BoardResult(board_url, current.anuncios, current.clicks, True)
        except requests.RequestException:
            return BoardResult(board_url, current.anuncios, current.clicks, True)
        by_id = {row["id"]: row for row in current.anuncios}
        for row in archive:
            by_id.setdefault(row["id"], row)
        return BoardResult(board_url, list(by_id.values()), current.clicks + 1, current.truncated)

    @staticmethod
    def parse_projects(page: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(page, "html.parser")
        rows = {}
        for anchor in soup.select("a[href]"):
            title = anchor.get_text(" ", strip=True)
            url = anchor["href"].split("#", 1)[0].rstrip("/")
            if (not title or urlparse(url).hostname != "www.alcoletge.cat"
                    or not url.startswith(PROJECTS_URL + "/")):
                continue
            key = "alcoletge-proy-" + hashlib.sha256(url.encode()).hexdigest()[:16]
            rows[url] = {
                "id": key, "municipio": "Alcoletge", "codigo_ine": "25012",
                "titulo": title, "tipo": "expediente urbanístico", "url": url,
                "inventory_url": PROJECTS_URL, "source": "ayuntamiento",
                "origen": "inventario_expedients_urbanistics",
                "publication_ready": False, "geometry_status": "unavailable",
            }
        if not rows:
            raise ValueError("El inventario municipal no expone expedientes urbanísticos")
        return list(rows.values())

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PROJECTS_URL, timeout=30, headers={"User-Agent": "homes-municipio-alcoletge/1.0"})
        response.raise_for_status()
        rows = self.parse_projects(response.text)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PROJECTS_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
