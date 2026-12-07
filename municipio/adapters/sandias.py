"""Sandiás municipal planning record and shared Gestiona notice board."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_URL = "https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES"
BOARD_URL = "https://sandias.sedelectronica.gal/board/"
MUNICIPAL_PLANNING_URL = "https://www.sandias.es/urbanismo/"
INE_CODE = "32077"


class _PlanningTable(HTMLParser):
    """Read the municipality's row in SIOTUGA's published status inventory."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_row = False
        self.in_cell = False
        self.cell: list[str] = []
        self.cells: list[str] = []
        self.row_links: list[str] = []
        self.rows: list[tuple[list[str], list[str]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "tr":
            self.in_row = True
            self.cells = []
            self.row_links = []
        elif tag in ("td", "th") and self.in_row:
            self.in_cell = True
            self.cell = []
        elif tag == "a" and self.in_row:
            href = attrs_dict.get("href")
            if href:
                self.row_links.append(href)

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            self.cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self.in_cell:
            self.cells.append(" ".join("".join(self.cell).split()))
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            self.rows.append((self.cells[:], self.row_links[:]))
            self.in_row = False


def parse_planning(html: str) -> list[dict[str, Any]]:
    parser = _PlanningTable()
    parser.feed(html)
    matched = [(cells, links) for cells, links in parser.rows if cells and cells[0] == INE_CODE]
    if len(matched) != 1:
        raise ValueError("SIOTUGA no expone una fila única para Sandiás (INE 32077)")
    cells, links = matched[0]
    if len(cells) < 5 or "plan xeral" not in cells[2].casefold():
        raise ValueError("SIOTUGA ya no identifica el PXOM vigente de Sandiás")
    try:
        approval_date = date.fromisoformat(cells[3]).isoformat()
    except (ValueError, IndexError):
        raise ValueError("SIOTUGA no publica una fecha de aprobación válida para Sandiás") from None
    inventory_href = next((href for href in links if "idconcello=32077" in href), None)
    inventory_url = urljoin(PLANNING_URL, inventory_href) if inventory_href else PLANNING_URL
    plan_title = "Plan xeral de ordenación municipal de Sandiás (PXOM)"
    return [{
        "id": "sandias-pxom-" + hashlib.sha256((INE_CODE + "|" + inventory_url).encode()).hexdigest()[:16],
        "municipio": "Sandiás",
        "codigo_ine": INE_CODE,
        "titulo": plan_title,
        "tipo": "Plan xeral de ordenación municipal",
        "fase": "aprobación definitiva",
        "fecha": None,
        "fecha_aprob": approval_date,
        "url": PLANNING_URL,
        "url_documento": inventory_url,
        "url_municipal": MUNICIPAL_PLANNING_URL,
        "source": "ayuntamiento",
        "origen": "planeamento_municipal",
        "descripcion": f"{cells[4]}. Instrumento urbanístico xeral vixente que consta no inventario oficial SIOTUGA.",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "SIOTUGA lista un servizo WMS, pero non se verificou xeometría do expediente vinculada a este rexistro.",
    }]


class SandiasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.sandias.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={"User-Agent": "homes-municipio-sandias/1.0"})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("La tabla SIOTUGA supera el límite local de lectura")
            charset = response.headers.get_content_charset() or "utf-8"
            rows = parse_planning(body.decode(charset, errors="replace"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "Non se verificou un rexistro público de licenzas outorgadas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

