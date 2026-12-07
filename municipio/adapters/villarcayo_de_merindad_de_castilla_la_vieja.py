"""Official notice boards and planning register for Villarcayo de M.C.V."""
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

BOARD_URL = "https://villarcayomcv.sedelectronica.es/board/"
EMPLOYMENT_BOARD_URL = "https://villarcayomcv.sedelectronica.es/board/9753e838-f59b-11de-b600-00237da12c6a/"
PLANNING_URL = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
    "?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=09&municipio=903"
)
PLANNING_PAGE_SIZE = 15
MAX_PAGE_BYTES = 2_000_000


class _TableRows(HTMLParser):
    """Keep table-cell text and row attributes for the official planning list."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_row = False
        self.in_cell = False
        self.row: list[str] = []
        self.cell: list[str] = []
        self.row_attrs: dict[str, str] = {}
        self.rows: list[tuple[list[str], dict[str, str]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {k: v or "" for k, v in attrs}
        if tag == "tr":
            self.in_row, self.row, self.row_attrs = True, [], values
        elif tag == "a" and self.in_row and values.get("onclick"):
            self.row_attrs.setdefault("onclick", values["onclick"])
        elif tag in ("td", "th") and self.in_row:
            self.in_cell, self.cell = True, []
        elif tag == "a" and self.in_row and self.in_cell:
            self.cell.append(" ")

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            self.cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self.in_cell:
            self.row.append(" ".join("".join(self.cell).split()))
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            if self.row:
                self.rows.append((self.row, self.row_attrs))
            self.in_row = False


def _iso_date(raw: str) -> str | None:
    match = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", raw)
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_planning_page(page: str, source_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    parsed = _TableRows()
    parsed.feed(page)
    out: list[dict[str, Any]] = []
    for cells, attrs in parsed.rows:
        if len(cells) < 5 or cells[0] == "Libro" or not cells[4]:
            continue
        # The register's official onclick carries its durable dossier reference.
        match = re.search(r"doGoBoletin\(\s*'([^']+)'\s*,\s*'([^']+)'", attrs.get("onclick", ""))
        record_id, source_id = match.groups() if match else (None, None)
        # A few oldest official rows have no publication date or bulletin link.
        # Keep them using the exact row text as a stable fallback identity.
        identity = source_id or "|".join(cells[:5])
        out.append({
            "id": "villarcayo-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "municipio": "Villarcayo de Merindad de Castilla la Vieja",
            "codigo_ine": "09903",
            "titulo": cells[4],
            "tipo": cells[1],
            "libro": cells[0],
            "fecha_publicacion": _iso_date(cells[2]),
            "fecha_acuerdo": _iso_date(cells[3]),
            "url": source_url,
            "source": "Junta de Castilla y León, Archivo de Planeamiento",
            "origen": "registro_planeamiento_municipal",
            "source_id": source_id,
            "registro_id": record_id,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registro público enumera documentos, sin geometría vinculada.",
        })
    return out


def _fetch(url: str) -> str:
    request = Request(url, headers={"User-Agent": "homes-municipio-villarcayo/1.0"})
    with urlopen(request, timeout=40) as response:
        raw = response.read(MAX_PAGE_BYTES + 1)
        if len(raw) > MAX_PAGE_BYTES:
            raise ValueError(f"Respuesta oficial supera {MAX_PAGE_BYTES} bytes: {url}")
        return raw.decode(response.headers.get_content_charset() or "utf-8", "replace")


class VillarcayoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://villarcayo.burgos.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        results: list[BoardResult] = []
        failed = False
        for url in dict.fromkeys((board_url, EMPLOYMENT_BOARD_URL)):
            try:
                results.append(read_board(url, delay_s=float(self.config.get("request_delay_s", 0.4))))
            except Exception:
                failed = True
        if not results:
            raise RuntimeError("No se pudo leer ninguno de los tablones oficiales de Villarcayo")
        by_id: dict[str, dict[str, Any]] = {}
        for result in results:
            for record in result.anuncios:
                by_id.setdefault(record["id"], record)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=sum(result.clicks for result in results),
            truncated=failed or any(result.truncated for result in results),
        )

    def _planning_records(self) -> list[dict[str, Any]]:
        records: dict[str, dict[str, Any]] = {}
        for offset in range(0, 1000, PLANNING_PAGE_SIZE):
            url = PLANNING_URL if offset == 0 else PLANNING_URL + f"&pager.offset={offset}"
            page = _fetch(url)
            bounds = re.search(
                r"Mostrando resultados\s*<strong>\s*(\d+)-(\d+)\s*</strong>\s*"
                r"de\s*<strong>\s*(\d+)\s*</strong>", page, re.I,
            )
            if not bounds:
                raise ValueError(f"El archivo oficial no expone el paginador esperado: {url}")
            first, last, total = (int(value) for value in bounds.groups())
            if first != offset + 1 or last < first or last > total or total > 1000:
                raise ValueError(f"Paginación incompleta o repetida en el archivo oficial: {url}")
            page_records = parse_planning_page(page, PLANNING_URL)
            if len(page_records) != last - first + 1:
                raise ValueError(f"La página del archivo no contiene todas sus filas ({first}-{last}): {url}")
            for record in page_records:
                if record["id"] in records:
                    raise ValueError(f"Registro duplicado entre páginas del archivo: {record['id']}")
                records[record["id"]] = record
            if last >= total:
                return list(records.values())
        raise ValueError("El archivo de planeamiento supera el límite local de páginas")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning_records()
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público municipal de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
