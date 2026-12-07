"""A Fonsagrada's public Gestiona board and SIOTUGA planning inventory."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://siotuga.xunta.gal/siotuga/urb?lang=es_ES"
INE_CODE = "27018"


class _PlanningTable(HTMLParser):
    """Extract table rows, keeping the government supplied INE identifier."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_row = False
        self.in_cell = False
        self.cell: list[str] = []
        self.cells: list[str] = []
        self.href = ""
        self.rows: list[tuple[list[str], str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "tr":
            self.in_row, self.cells, self.href = True, [], ""
        elif self.in_row and tag == "td":
            self.in_cell, self.cell = True, []
        elif self.in_row and tag == "a":
            href = attrs_dict.get("href") or ""
            if "inventario.php" in href:
                self.href = href

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            self.cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self.in_cell:
            self.cells.append(" ".join("".join(self.cell).split()))
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            self.rows.append((self.cells[:], self.href))
            self.in_row = False


class AFonsagradaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://concelloafonsagrada.sedelectronica.es")

    @staticmethod
    def parse_planning(html: str) -> list[dict[str, Any]]:
        parser = _PlanningTable()
        parser.feed(html)
        row = next((cells for cells, _ in parser.rows if len(cells) >= 5 and cells[0] == INE_CODE), None)
        if row is None:
            raise ValueError("SIOTUGA no devolvió la fila de planeamiento INE 27018")
        _, href = next((cells, href) for cells, href in parser.rows if len(cells) >= 5 and cells[0] == INE_CODE)
        title, approval, status = row[2], row[3], row[4]
        if not title or not approval or not status:
            raise ValueError("Fila de planeamiento SIOTUGA incompleta")
        inventory_url = "https://siotuga.xunta.gal/siotuga/" + href if href else PLANNING_URL
        stable = hashlib.sha256(f"{INE_CODE}|{inventory_url}|{title}".encode()).hexdigest()[:16]
        return [{
            "id": f"a-fonsagrada-proy-siotuga-{stable}",
            "municipio": "A Fonsagrada",
            "codigo_ine": INE_CODE,
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fase": status,
            "fecha": None,
            "fecha_aprob": approval,
            "url": PLANNING_URL,
            "url_documento": inventory_url,
            "source": "ayuntamiento",
            "origen": "SIOTUGA inventario municipal de planeamiento",
            "descripcion": f"Planeamiento xeral vixente: {title}. {status}.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registro público de SIOTUGA no aporta geometría descargada en este adaptador.",
        }]

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={"User-Agent": "homes-municipio-a-fonsagrada/1.0"})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("SIOTUGA supera el límite de lectura")
            rows = self.parse_planning(body.decode(response.headers.get_content_charset() or "utf-8"))
        return {**self._write(out_jsonl, rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "status": "disabled", "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
