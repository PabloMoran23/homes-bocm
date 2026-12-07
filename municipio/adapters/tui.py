"""Tui municipal notice board and current PXOM inventory."""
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

PLANNING_URL = "https://www.tui.gal/es/plan-xeral-de-ordenacion-municipal"
PLANNING_HOST = "www.tui.gal"
INE_CODE = "36055"


def parse_planning_page(page: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Return the verified municipal PXOM with its published plan PDFs."""
    soup = BeautifulSoup(page, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    text = " ".join(soup.stripped_strings)
    if "Plan Xeral de Ordenación Municipal de Tui" not in text and "Plan Xeral de Ordenación Municipal" not in title:
        raise ValueError("Tui municipal PXOM page no longer identifies the plan")
    links: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        if (parsed.hostname or "").lower() != PLANNING_HOST or not parsed.path.lower().endswith(".pdf"):
            continue
        if "/archivos/PXOM_FEB2011/" not in parsed.path:
            continue
        links[href] = {"titulo": anchor.get_text(" ", strip=True) or Path(parsed.path).name, "url": href}
    if not links:
        raise ValueError("Tui PXOM source exposes no plan documents")
    identity = f"{page_url}|pxom-tui"
    return [{
        "id": "tui-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
        "municipio": "Tui",
        "codigo_ine": INE_CODE,
        "titulo": "Plan Xeral de Ordenación Municipal de Tui (PXOM)",
        "tipo": "PXOM",
        "fase": "planeamiento municipal vigente",
        "fecha": None,
        "fecha_publicacion": None,
        "url": page_url,
        "url_documento": links[next(iter(sorted(links)))]["url"],
        "documentos": [links[key] for key in sorted(links)],
        "descripcion": "PXOM municipal. La página indica que el documento refundido se adaptó a la orden de aprobación definitiva de 26 de enero de 2011.",
        "source": "ayuntamiento",
        "origen": "planeamiento_municipal",
        "publication_ready": False,
        "geometry_status": "No se publican geometrías de proyectos individualizados en esta fuente.",
        "lat": None,
        "lon": None,
        "geometry": None,
    }]


class TuiAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://concellotui.sedelectronica.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Tui is on ePúblico Gestiona: use the common session-aware, all-pages reader.
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            insecure_ssl=self.config.get("insecure_ssl") is True,
            user_agent=str(self.config.get("user_agent", "homes-municipio-tui/1.0")),
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        url = str(self.config.get("planning_url") or PLANNING_URL)
        response = requests.get(url, timeout=30, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-tui/1.0")})
        response.raise_for_status()
        if (urlparse(response.url).hostname or "").lower() != PLANNING_HOST:
            raise ValueError("Unexpected redirect away from the official Tui PXOM page")
        rows = parse_planning_page(response.text, response.url)
        result = self._write(out_jsonl, rows)
        return {**result, "source": response.url, "publication_ready": False, "documents": len(rows[0]["documentos"])}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
