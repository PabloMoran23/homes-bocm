"""Bermillo de Sayago's official Gestiona board and planning inventory."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BASE_URL = "https://aytobermillodesayago.es"
PLANNING_URL = BASE_URL + "/urbanistica.html"
INE = "49023"


class BermilloDeSayagoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or BASE_URL)

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona reader follows every exposed “Mostrar más” request and retains
        # all categories. The shared runner marks captures pending classification.
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )

    @staticmethod
    def parse_planning(html: str) -> list[dict[str, Any]]:
        """Parse the named municipal planning documents currently listed online."""
        from bs4 import BeautifulSoup
        import hashlib

        soup = BeautifulSoup(html, "html.parser")
        records = []
        for heading in soup.find_all("h4"):
            title = " ".join(heading.get_text(" ", strip=True).split())
            if "MODIFICACION PUNTUAL DE LAS NORMAS URBANISTICAS" not in title.upper():
                continue
            documents: dict[str, str] = {}
            for sibling in heading.next_siblings:
                if getattr(sibling, "name", None) == "h4":
                    break
                links = ([sibling] if getattr(sibling, "name", None) == "a" else [])
                links += getattr(sibling, "select", lambda *_: [])("a[href]")
                for a in links:
                    label = " ".join(a.get_text(" ", strip=True).split())
                    url = urljoin(PLANNING_URL, a["href"])
                    if url.lower().endswith(".pdf") and "/images/urbanistica/" in url:
                        documents.setdefault(url, label or url.rsplit("/", 1)[-1])
            if not documents:
                raise ValueError(f"Planning record has no linked documents: {title}")
            key = "bermillo-plan-" + hashlib.sha256((PLANNING_URL + title).encode()).hexdigest()[:16]
            records.append({
                "id": key, "municipio": "Bermillo de Sayago", "codigo_ine": INE,
                "titulo": title, "tipo": "modificacion_normas_urbanisticas",
                "fecha": None, "fecha_publicacion": None, "url": PLANNING_URL,
                "source": "ayuntamiento", "origen": "inventario_planeamiento_municipal",
                "documentos": [{"titulo": name, "url": url} for url, name in documents.items()],
                "publication_ready": False, "geometry_status": "No se publica geometría verificable en esta ficha",
            })
        if not records:
            raise ValueError("The official municipal page no longer exposes a named planning record")
        return records

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        from municipio.http import fetch_text
        return self._write(out_jsonl, self.parse_planning(fetch_text(PLANNING_URL)))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"disabled": True, "reason": "No se verificó un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
