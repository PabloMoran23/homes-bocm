"""Alcañices municipal notices and official Castilla y León planning records."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://alcanices.sedelectronica.es/board/"
PLAU_URL = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
    "?blnfoPublica=N&provincia=49&municipio=003"
)
PLAU_BASE = "https://servicios.jcyl.es/PlanPublica/"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso(value: str) -> str | None:
    match = _DMY.fullmatch(value.strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


class _PlauTable(HTMLParser):
    """Extract the public results table without depending on optional parsers."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_row = False
        self.in_cell = False
        self.cells: list[str] = []
        self.row: list[str] = []
        self.rows: list[list[str]] = []
        self.row_links: list[list[str | None]] = []
        self.text: list[str] = []
        self.links: list[str | None] = []
        self.link: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "tr":
            self.in_row, self.row, self.links = True, [], []
        elif tag == "td" and self.in_row:
            self.in_cell, self.text, self.link = True, [], None
        elif tag == "a" and self.in_cell:
            onclick = attrs_dict.get("onclick") or ""
            match = re.search(r"doGoBoletin\('(\d+)'", onclick)
            href = attrs_dict.get("href") or ""
            id_match = re.search(r"[?&]cDocId=(\d+)", href)
            self.link = match.group(1) if match else (id_match.group(1) if id_match else None)

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self.in_cell:
            self.row.append(" ".join("".join(self.text).split()))
            self.links.append(self.link)
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            if self.row:
                self.rows.append(self.row)
                self.row_links.append(self.links)
            self.in_row = False


def parse_plau(html: str) -> list[dict[str, Any]]:
    """Parse all published records shown in Alcañices' official PLAU list."""
    parser = _PlauTable()
    parser.feed(html)
    rows: list[dict[str, Any]] = []
    for row_index, cells in enumerate(parser.rows):
        if len(cells) < 5 or not re.fullmatch(r"[A-Z]{2,5}", cells[0]):
            continue
        # Header/help rows are not dated instrument records.
        publication = _iso(cells[2])
        agreement = _iso(cells[3])
        title = cells[4].strip()
        if not title or not publication:
            continue
        # The source provides the municipal document identity on its bulletin link.
        doc_id = next(
            (link for link in parser.row_links[row_index] if link and link.isdigit()),
            None,
        )
        if not doc_id:
            doc_id = hashlib.sha256(
                f"49003|{cells[0]}|{cells[1]}|{publication}|{title}".encode("utf-8")
            ).hexdigest()[:16]
        category = cells[1]
        doc_url = f"{PLAU_BASE}openDocuIndice.do?cDocId={doc_id}"
        rows.append(
            {
                "id": f"alcanices-plau-{doc_id}",
                "municipio": "Alcañices",
                "codigo_ine": "49003",
                "titulo": title,
                "tipo": f"{cells[0]}:{category}",
                "fase": "publicado en PLAU",
                "fecha": None,
                "fecha_publicacion": publication,
                "fecha_acuerdo": agreement,
                "url": PLAU_URL,
                "url_documento": doc_url,
                "source": "Junta de Castilla y León · PLAU",
                "origen": "planeamiento_urbanistico",
                "documento_id": doc_id,
                "descripcion": title,
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "El PLAU ofrece documentación, no geometría por expediente.",
            }
        )
    return rows


class AlcanicesAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://alcanices.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared Gestiona reader for the complete public notice board."""
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))

    @staticmethod
    def parse_projects(html: str) -> list[dict[str, Any]]:
        return parse_plau(html)

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(
            PLAU_URL,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-alcanices/1.0")},
        )
        with urlopen(request, timeout=30) as response:
            body = response.read(3_000_001)
            if len(body) > 3_000_000:
                raise ValueError("Alcañices PLAU response exceeds bounded response size")
            records = parse_plau(body.decode(response.headers.get_content_charset() or "utf-8"))
        if not records:
            raise ValueError("Alcañices PLAU returned no parseable public planning records")
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(
            "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
            encoding="utf-8",
        )
        return {"status": "ok", "rows": len(records), "source": PLAU_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público municipal de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
