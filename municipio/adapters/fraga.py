"""Fraga's official planning summary and portal adapter.

Notices are read by the shared Gestiona reader configured in the manifest.
The separate project snapshot comes from Aragón's SIUa planning inventory.
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter

INVENTORY_URL = (
    "https://icearagon.aragon.es/inventarioSIUa/inventarioSIUA.jsp"
    "?CMUNIINE=22112&CARPETA=22112_Fraga"
)


class _Rows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[list[tuple[str, str]]] = []
        self.row: list[tuple[str, str]] | None = None
        self.cell: list[str] | None = None
        self.href = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "tr":
            self.row = []
        elif tag in {"td", "th"} and self.row is not None:
            self.cell = []
            self.href = ""
        elif tag == "a" and self.cell is not None:
            self.href = attrs.get("href", "")

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag in {"td", "th"} and self.cell is not None and self.row is not None:
            self.row.append((" ".join("".join(self.cell).split()), self.href))
            self.cell = None
            self.href = ""
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None


def _iso_dmy(value: str) -> str | None:
    match = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", value)
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


class FragaAyuntamientoAdapter(AyuntamientoAdapter):
    """Official Fraga sources: SIUa inventory and Gestiona notice board."""

    @staticmethod
    def parse_projects(page: str) -> list[dict[str, Any]]:
        parsed = _Rows()
        parsed.feed(page)
        matches = [row for row in parsed.rows if len(row) >= 12 and row[0][0] == "22112"]
        if len(matches) != 1:
            raise ValueError(f"Expected one Fraga row in SIUa inventory, found {len(matches)}")
        row = matches[0]
        if row[2][0].casefold() != "fraga" or row[7][0] != "PGOU":
            raise ValueError("SIUa no longer identifies Fraga's current instrument as PGOU")
        approval_date = _iso_dmy(row[8][0])
        if not approval_date:
            raise ValueError("SIUa Fraga PGOU approval date is missing or invalid")
        modifications = row[11][0]
        if not modifications.isdigit():
            raise ValueError("SIUa Fraga modification count is not numeric")
        return [{
            "id": "fraga-proy-" + hashlib.sha256("SIUa|22112|PGOU".encode()).hexdigest()[:16],
            "municipio": "Fraga",
            "codigo_ine": "22112",
            "titulo": "Plan General de Ordenación Urbana de Fraga (PGOU)",
            "tipo": "PGOU",
            "fase": "instrumento vigente en inventario SIUa",
            "fecha": None,
            "fecha_aprob": approval_date,
            "fecha_publicacion": _iso_dmy(row[9][0]),
            "url": INVENTORY_URL,
            "url_documento": None,
            "source": "SIUa Gobierno de Aragón",
            "origen": "inventario_planeamiento_vigente",
            "modificaciones_registradas": int(modifications),
            "descripcion": (
                "El inventario SIUa identifica este PGOU como figura vigente para Fraga "
                f"y contabiliza {modifications} modificaciones. No desglosa esas modificaciones "
                "en esta fila del inventario."
            ),
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El inventario consultado no proporciona geometría en esta ficha",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = urllib.request.Request(
            INVENTORY_URL,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-fraga/1.0")},
        )
        with urllib.request.urlopen(request, timeout=40) as response:
            payload = response.read(2_000_001)
            if len(payload) > 2_000_000:
                raise ValueError("Fraga SIUa inventory exceeds bounded response size")
            page = payload.decode(response.headers.get_content_charset() or "utf-8")
        rows = self.parse_projects(page)
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": INVENTORY_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public register of granted licences")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
