"""Trabada official planning feed and public Gestiona notice board."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://siotuga.xunta.gal/siotuga/urb?lang=es_ES"
PLAN_DOCUMENT_URL = "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/TRABADA/documents/28451no001.pdf"
BOARD_URL = "https://trabada.sedelectronica.gal/board"


class _Rows(HTMLParser):
    """Minimal deterministic table reader for SIOTUGA's published inventory."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_row = False
        self.in_cell = False
        self.cell: list[str] = []
        self.cells: list[str] = []
        self.rows: list[list[str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self.in_row, self.cells = True, []
        elif tag in ("td", "th") and self.in_row:
            self.in_cell, self.cell = True, []

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            self.cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self.in_cell:
            self.cells.append(" ".join("".join(self.cell).split()))
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            self.rows.append(self.cells)
            self.in_row = False


def parse_planning(html: str) -> list[dict[str, Any]]:
    parser = _Rows()
    parser.feed(html)
    for row in parser.rows:
        if len(row) >= 5 and row[0].strip() == "27061" and row[1].strip().lower() == "trabada":
            plan_type, approved, status = row[2].strip(), row[3].strip(), row[4].strip()
            if plan_type != "Plan Básico Municipal" or approved != "2022-08-05":
                raise ValueError("SIOTUGA changed Trabada's verified planning record")
            try:
                date.fromisoformat(approved)
            except ValueError as exc:
                raise ValueError("Invalid approval date in SIOTUGA") from exc
            identity = "27061|Plan Básico Municipal|2022-08-05"
            return [{
                "id": "trabada-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:14],
                "municipio": "Trabada", "codigo_ine": "27061",
                "titulo": "Plan Básico Municipal de Trabada",
                "tipo": plan_type, "fase": "aprobación definitiva",
                "fecha": None, "fecha_aprob": approved, "fecha_publicacion": "2022-08-22",
                "url": PLANNING_URL, "url_documento": PLAN_DOCUMENT_URL,
                "source": "ayuntamiento", "origen": "inventario_planeamiento_siotuga",
                "descripcion": status,
                "lat": None, "lon": None, "geometry": None,
                "publication_ready": False,
                "geometry_status": "No se publica geometría de expediente en este inventario",
            }]
    raise ValueError("No se encontró el registro oficial de Trabada en SIOTUGA")


class TrabadaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://trabada.gal/")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The site is branded esPublico Gestiona and serves the same Wicket board
        # contract; passing its explicit .gal URL avoids the reader's .es discovery.
        return read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-trabada/1.0")})
        with urlopen(request, timeout=30) as response:
            body = response.read(5_000_001)
            if len(body) > 5_000_000:
                raise ValueError("SIOTUGA response exceeds 5 MB")
            rows = parse_planning(body.decode(response.headers.get_content_charset() or "utf-8"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
