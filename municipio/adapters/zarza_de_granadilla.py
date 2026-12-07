"""Official Zarza de Granadilla notice board and SITEX planning register."""
from __future__ import annotations

import json
import re
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://zarzadegranadilla.sedelectronica.es/board/"
SITEX_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
SITEX_HOST = "sitex.juntaex.es"
USER_AGENT = "homes-municipio-zarza-de-granadilla/1.0"


class _RegisterParser(HTMLParser):
    """Extract complete register rows and their official record links."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._in_row = False
        self._in_cell = False
        self._cell_parts: list[str] = []
        self._cells: list[str] = []
        self._href = ""
        self.rows: list[tuple[list[str], str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "tr":
            self._in_row = True
            self._cells = []
            self._href = ""
        elif self._in_row and tag in {"td", "th"}:
            self._in_cell = True
            self._cell_parts = []
        elif self._in_row and tag == "a":
            self._href = attrs_dict.get("href") or self._href

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._cell_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"} and self._in_cell:
            self._cells.append(" ".join("".join(self._cell_parts).split()))
            self._in_cell = False
        elif tag == "tr" and self._in_row:
            if self._cells:
                self.rows.append((self._cells, self._href))
            self._in_row = False


def _iso_dmy(value: str) -> str:
    return datetime.strptime(value, "%d/%m/%Y").date().isoformat()


def parse_sitex_register(page: str, source_url: str = SITEX_URL) -> list[dict[str, Any]]:
    """Return every SITEX register item explicitly assigned to this municipality."""
    if urlparse(source_url).hostname != SITEX_HOST or "/SITEX/ptofiguras/ripu" not in urlparse(source_url).path:
        raise ValueError("Unexpected SITEX register URL")
    parser = _RegisterParser()
    parser.feed(page)
    rows: dict[str, dict[str, Any]] = {}
    for cells, href in parser.rows:
        if len(cells) < 6 or cells[3].casefold() != "zarza de granadilla":
            continue
        register_id, registered, figure, _municipality, status, _link_text = cells[:6]
        # SITEX exposes the record number in the official detail URL.
        match = re.search(r"[?&]ptofigura=(\d+)", href)
        if not match:
            continue
        record_id = match.group(1)
        detail_url = urljoin("https://sitex.juntaex.es", href)
        if urlparse(detail_url).hostname != SITEX_HOST:
            continue
        key = "zarza-granadilla-plan-sitex-" + record_id
        rows[key] = {
            "id": key,
            "municipio": "Zarza de Granadilla",
            "codigo_ine": "10216",
            "titulo": f"{figure} — {register_id}",
            "tipo": "instrumento de planeamiento urbanístico",
            "fase": status,
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_registro": _iso_dmy(registered),
            "registro_id": register_id,
            "referencia_figura": figure,
            "url": detail_url,
            "inventory_url": source_url,
            "source": "ayuntamiento",
            "origen": "registro_oficial_planeamiento_sitex",
            "publication_ready": False,
            "geometry": None,
            "geometry_status": "El registro SITEX consultado no aporta geometría en esta ficha",
        }
    if not rows:
        raise ValueError("SITEX register did not expose Zarza de Granadilla records")
    return list(rows.values())


class ZarzaDeGranadillaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://zarzadegranadilla.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != "zarzadegranadilla.sedelectronica.es":
            raise ValueError("Unexpected municipal notice board host")
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(SITEX_URL, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=45) as response:
            if urlparse(response.geturl()).hostname != SITEX_HOST:
                raise ValueError("Unexpected SITEX redirect")
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("SITEX register exceeds bounded response size")
            charset = response.headers.get_content_charset() or "utf-8"
        rows = parse_sitex_register(body.decode(charset))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SITEX_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
