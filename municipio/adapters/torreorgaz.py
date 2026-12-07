"""Torreorgaz official notice board and urban planning inventory."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SITEX_LIST_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/listadoresultadossigcat"
SITEX_RECORDS_URL = "https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=37074"
_DATE = re.compile(r"fecha publicación A\.D\.\s*:\s*(\d{2}/\d{2}/\d{4})", re.I)
_RECORD_ID = re.compile(r"viewsigcat/(\d+)")


def parse_planning_inventory(fragment: str, source_url: str = SITEX_LIST_URL) -> list[dict]:
    """Parse the municipality-specific SITEX results; source gives title/status/date."""
    soup = BeautifulSoup(fragment, "html.parser")
    rows: dict[str, dict] = {}
    for anchor in soup.select("a.unenlaceafiguradeplaneamiento[onclick]"):
        onclick = anchor.get("onclick", "")
        match = _RECORD_ID.search(onclick)
        if not match:
            continue
        title = anchor.get("title", "").strip()
        label = anchor.get_text(" ", strip=True)
        if not title or not label:
            continue
        record_url = urljoin("https://sitex.juntaex.es", f"/SITEX/ptofiguras/viewsigcat/{match.group(1)}")
        if urlparse(record_url).hostname != "sitex.juntaex.es":
            continue
        date_match = _DATE.search(title)
        published = None
        if date_match:
            try:
                published = datetime.strptime(date_match.group(1), "%d/%m/%Y").date().isoformat()
            except ValueError:
                published = None
        title = re.sub(r"\s*\(fecha publicación A\.D\.\s*:\s*\d{2}/\d{2}/\d{4}\)\s*", "", title, flags=re.I).strip()
        title = re.sub(r"\s+-\s*$", "", title).strip()
        identifier = match.group(1)
        rows.setdefault(identifier, {
            "id": f"torreorgaz-sitex-{identifier}",
            "municipio": "Torreorgaz",
            "codigo_ine": "10193",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "estado_planeamiento": label.rsplit(" - ", 1)[-1] if " - " in label else None,
            "fecha_publicacion": published,
            "url": record_url,
            "inventory_url": source_url,
            "source": "SITEX Junta de Extremadura",
            "origen": "inventario_planeamiento",
            "publication_ready": False,
            "geometry_status": "unavailable",
        })
    if not rows:
        raise ValueError("SITEX devolvió un listado vacío o de estructura desconocida")
    return list(rows.values())


class TorreorgazAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "municipal_planning_register"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.post(
            SITEX_LIST_URL,
            data={"municipioseleccionado": "480"},
            headers={"X-Update": "planeamientosindex", "User-Agent": "homes-municipio-torreorgaz/1.0"},
            timeout=30,
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != "sitex.juntaex.es":
            raise ValueError("Unexpected SITEX redirect")
        rows = parse_planning_inventory(response.text, SITEX_RECORDS_URL)
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public municipal licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)
