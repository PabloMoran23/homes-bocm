"""A Pastoriza official SIOTUGA planning record and Gestiona board access."""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

INE = "27044"
SIOTUGA_URL = "https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES"
SIOTUGA_INVENTORY = "https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27044"
APPROVAL_ORDER = "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/APASTORIZA/documents/27826no001.pdf"
BOARD_URL = "https://apastoriza.sedelectronica.gal/board/"


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cells: list[list[str]] = []
        self.current: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self.cells.append([])
        elif tag in {"td", "th"} and self.cells:
            self.current = []

    def handle_data(self, data: str) -> None:
        if self.current is not None:
            self.current.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"} and self.current is not None:
            self.cells[-1].append(" ".join("".join(self.current).split()))
            self.current = None


def parse_planning_record(page: str) -> dict[str, Any]:
    """Extract the municipality's row from SIOTUGA's official planning list."""
    parser = _Text()
    parser.feed(page)
    for row in parser.cells:
        if len(row) >= 5 and row[0].strip() == INE:
            title = html.unescape(row[2]).strip()
            try:
                approval_date = date.fromisoformat(row[3].strip()).isoformat()
            except ValueError as exc:
                raise ValueError(f"SIOTUGA approval date is not ISO: {row[3]!r}") from exc
            if not title or "planeamento" not in row[4].lower():
                raise ValueError("SIOTUGA A Pastoriza row is not a verified planning entry")
            return {
                "id": "a-pastoriza-pxom-" + hashlib.sha256(f"{INE}|{title}|{approval_date}".encode()).hexdigest()[:16],
                "municipio": "A Pastoriza",
                "codigo_ine": INE,
                "titulo": f"{title} de A Pastoriza",
                "tipo": title,
                "fase": row[4].strip(),
                "fecha": None,
                "fecha_aprob": approval_date,
                "fecha_publicacion": None,
                "url": SIOTUGA_URL,
                "url_inventario": SIOTUGA_INVENTORY,
                "url_documento": APPROVAL_ORDER,
                "source": "xunta_galicia",
                "origen": "inventario_planeamento_siotuga",
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "SIOTUGA identifica o planeamento municipal; non se asignan coordenadas ao expediente.",
            }
    raise ValueError(f"SIOTUGA no longer exposes planning row for INE {INE}")


class APastorizaAdapter(AyuntamientoAdapter):
    """Read all municipal Gestiona notices and the official planning inventory."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        response = requests.get(SIOTUGA_URL, timeout=30, headers={"User-Agent": "homes-municipio-a-pastoriza/1.0"})
        response.raise_for_status()
        rows = [parse_planning_record(response.content.decode("utf-8"))]
        result = self._write(out_jsonl, rows)
        return {**result, "source": SIOTUGA_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self.update_proyectos(out_jsonl, Path())

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        result = self._write(out_jsonl, [])
        return {**result, "status": "disabled", "reason": "No se verificó un registro público fiable de licenzas concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
