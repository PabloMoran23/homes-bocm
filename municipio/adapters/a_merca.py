"""Official A Merca planning inventory and disabled licence capture."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES"
INE_CODE = "32047"


class _Rows(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_row = False
        self.in_cell = False
        self.current: list[str] = []
        self.cells: list[str] = []
        self.rows: list[list[str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self.in_row, self.cells = True, []
        elif tag == "td" and self.in_row:
            self.in_cell, self.current = True, []

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            value = " ".join(data.split())
            if value:
                self.current.append(value)

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self.in_cell:
            self.cells.append(" ".join(self.current))
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            self.rows.append(self.cells)
            self.in_row = False


def parse_planning_inventory(document: str) -> list[dict[str, Any]]:
    """Return the municipality's explicit current general-plan inventory row."""
    parsed = _Rows()
    parsed.feed(document)
    matches = [row for row in parsed.rows if len(row) >= 5 and row[0] == INE_CODE]
    if len(matches) != 1:
        raise ValueError(f"SIOTUGA expected one row for INE {INE_CODE}; got {len(matches)}")
    row = matches[0]
    if "plan" not in row[2].lower() or not row[3]:
        raise ValueError("SIOTUGA row has no dated planning instrument")
    title = f"{row[2]} de A Merca"
    return [{
        "id": "a-merca-plan-" + hashlib.sha256(f"{INE_CODE}|{row[2]}".encode()).hexdigest()[:14],
        "municipio": "A Merca",
        "codigo_ine": INE_CODE,
        "titulo": title,
        "tipo": "planeamiento urbanístico",
        "fase": row[4],
        "fecha": None,
        "fecha_publicacion": None,
        "fecha_aprob": row[3],
        "url": PLANNING_URL,
        "url_documento": "https://amerca.sedelectronica.gal/transparency/d5c20452-d894-42ee-aece-481d1abd71f5/",
        "source": "ayuntamiento",
        "origen": "inventario_urbanismo_siotuga",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría asociada a un proyecto municipal.",
        "descripcion": f"Instrumento vigente según el inventario municipal SIOTUGA: {row[2]}; {row[4]}.",
    }]


class AMercaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://amerca.sedelectronica.gal")

    def _planning_records(self) -> list[dict[str, Any]]:
        request = Request(PLANNING_URL, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-a-merca/1.0")})
        with urlopen(request, timeout=45) as response:
            body = response.read(5_000_001)
            if len(body) > 5_000_000:
                raise ValueError("SIOTUGA planning inventory exceeds bounded response size")
            document = body.decode(response.headers.get_content_charset() or "utf-8")
        return parse_planning_inventory(document)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning_records()
        self._write(out_jsonl, rows)
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
