"""Official El Real de la Jara notice board and urban planning sources."""
from __future__ import annotations

import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.request import HTTPCookieProcessor, Request, build_opener
from http.cookiejar import CookieJar

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.elrealdelajara.es/tablon-1.0/do/entradaPublica?ine=41080"
PLANNING_URL = (
    "https://transparencia.elrealdelajara.es/es/transparencia/indicadores-de-transparencia/"
    "indicador/Plan-General-de-Ordenacion-Urbana-PGOU-y-los-mapas-y-planos-que-lo-detallan-00059/"
)
USER_AGENT = "homes-municipio-el-real-de-la-jara/1.0"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+\d{1,2}:\d{2}:\d{2})?$")
_MAX_PAGES = 100


def _clean(value: str) -> str:
    return " ".join(value.split()).strip()


def _iso(value: str) -> str | None:
    match = _DMY.match(_clean(value))
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


class _BoardPage(HTMLParser):
    """Extract board grid rows and numbered pagination without filtering rows."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.board_heading_seen = False
        self.municipality_seen = False
        self.empty_confirmed = False
        self._table_depth = 0
        self._in_grid = False
        self._row: list[str] | None = None
        self._cell: list[str] | None = None
        self.rows: list[list[str]] = []
        self.pages: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        title_attr = (attr.get("title") or "").lower()
        if "tablón electrónico de edictos" in title_attr or "tablon electronico de edictos" in title_attr:
            self.board_heading_seen = True
        if tag == "table" and attr.get("id") == "row":
            self._in_grid = True
            self._table_depth = 1
        elif self._in_grid and tag == "table":
            self._table_depth += 1
        if self._in_grid and tag == "tr" and self._table_depth == 1:
            self._row = []
        elif self._row is not None and tag in {"td", "th"}:
            self._cell = []
        if tag == "a":
            title = attr.get("title") or ""
            href = attr.get("href") or ""
            if re.fullmatch(r"Go to page \d+", title, re.I) and href:
                self.pages.append(href)

    def handle_data(self, data: str) -> None:
        low = data.lower()
        if "tablón electrónico de edictos" in low or "tablon electronico de edictos" in low:
            self.board_heading_seen = True
        if "real de la jara (el)" in low:
            self.municipality_seen = True
        if self._cell is not None:
            self._cell.append(data)
        if "no existen edictos" in low or "no hay edictos" in low:
            self.empty_confirmed = True

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"} and self._cell is not None:
            assert self._row is not None
            self._row.append(_clean("".join(self._cell)))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if len(self._row) >= 11 and self._row[0] == "41080":
                self.rows.append(self._row)
            self._row = None
        elif tag == "table" and self._in_grid:
            self._table_depth -= 1
            if self._table_depth == 0:
                self._in_grid = False


def parse_board_page(page: str, page_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], list[str], bool]:
    parsed = _BoardPage()
    parsed.feed(page)
    if not (parsed.board_heading_seen and parsed.municipality_seen) and not parsed.empty_confirmed:
        raise ValueError(f"Not the official El Real de la Jara notice board: {page_url}")
    records: list[dict[str, Any]] = []
    for cells in parsed.rows:
        # Grid columns: INE, reference, subject/category, attachment URL,
        # diligence state, extract/title, origin/procedure, publication date,
        # publication status, permanent URL token, expiry, public-copy data.
        ine, reference, category, attachment, _diligence, title, origin, published, _status, permanent, expiry = cells[:11]
        if not reference or not title or not attachment:
            continue
        source_url = urljoin(page_url, attachment)
        if urlparse(source_url).hostname != "sede.elrealdelajara.es":
            continue
        rec: dict[str, Any] = {
            "id": f"el-real-de-la-jara-edict-{ine}-{reference}",
            "fuente": "dipusevilla_tablon_municipal",
            "codigo_ine": ine,
            "documento_id": reference,
            "url": source_url,
            "titulo": title,
            "extracto": title,
            "descripcion": title,
            "categoria": category or None,
            "procedimiento": origin or None,
            "fecha_publicacion": _iso(published),
            "fecha_fin": _iso(expiry),
            "url_permanente": (
                "https://sede.elrealdelajara.es/tablon-1.0/servlet/obtenerDocumentoUrlPermanente?pid="
                + permanent if permanent else None
            ),
            "adjuntos": [{"titulo": title, "url": source_url}],
        }
        records.append(rec)
    return records, parsed.pages, parsed.empty_confirmed


def read_board(
    board_url: str = BOARD_URL,
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = _MAX_PAGES,
) -> BoardResult:
    """Fetch every numbered page of the public, read-only municipal board."""
    if fetch is None:
        opener = build_opener(HTTPCookieProcessor(CookieJar()))

        def fetch(url: str) -> str:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with opener.open(req, timeout=40) as response:
                body = response.read(4_000_001)
                if len(body) > 4_000_000:
                    raise ValueError(f"Board page exceeds response limit: {url}")
                return body.decode(response.headers.get_content_charset() or "iso-8859-1", errors="replace")

    current = board_url
    visited: set[str] = set()
    rows_by_id: dict[str, dict[str, Any]] = {}
    page_count = 0
    truncated = False
    while current:
        if current in visited or page_count >= max_pages:
            truncated = True
            break
        visited.add(current)
        try:
            page = fetch(current)
            records, pages, empty = parse_board_page(page, current)
        except Exception:
            if page_count == 0:
                raise
            truncated = True
            break
        page_count += 1
        for rec in records:
            rows_by_id.setdefault(rec["id"], rec)
        if empty and not records:
            current = ""
            break
        current_query = parse_qs(urlparse(current).query)
        current_page = int(current_query.get("d-16544-p", ["1"])[0])
        forward = []
        for href in pages:
            target = urljoin(current, href)
            query = parse_qs(urlparse(target).query)
            target_page = int(query.get("d-16544-p", ["1"])[0])
            if target_page > current_page:
                forward.append((target_page, target))
        if not forward:
            current = ""
        else:
            _, next_page = min(forward)
            if next_page in visited:
                truncated = True
                current = ""
            else:
                current = next_page
    return BoardResult(board_url=board_url, anuncios=list(rows_by_id.values()), clicks=max(0, page_count - 1), truncated=truncated)


class _PlanningContent(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.links: list[dict[str, str]] = []
        self._anchor: dict[str, str] | None = None
        self._anchor_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._anchor = {key: value or "" for key, value in attrs}
            self._anchor_text = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)
        if self._anchor is not None:
            self._anchor_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor is not None:
            self.links.append({"href": self._anchor.get("href", ""), "title": _clean("".join(self._anchor_text))})
            self._anchor = None


def parse_planning_page(page: str) -> list[dict[str, Any]]:
    parsed = _PlanningContent()
    parsed.feed(page)
    text = _clean(" ".join(parsed.parts))
    if "PLAN BASICO DE ORDENACION MUNICIPAL" not in text.upper() or "EXPEDIENTE N.º: 92/2023" not in text.upper():
        raise ValueError("PBOM record not present in the official transparency page")
    documents = []
    for link in parsed.links:
        title = link["title"]
        if not title or not re.match(r"(?:0-Resumen|[1-5]-|[1-5][A-Z]-)", title, re.I):
            continue
        documents.append({"titulo": title, "url": urljoin(PLANNING_URL, link["href"])})
    excerpt = re.search(r"PLAN BASICO DE ORDENACION MUNICIPAL.*?EXPEDIENTE N.{0,3}: 92/2023(.*?)(?:DOCUMENTOS PBOM|Buscar)", text, re.I)
    detail = excerpt.group(1).strip() if excerpt else "PBOM municipal publicado en el portal de transparencia."
    return [{
        "id": "el-real-de-la-jara-pbom-expediente-92-2023",
        "municipio": "El Real de la Jara",
        "codigo_ine": "41080",
        "titulo": "Plan Básico de Ordenación Municipal de El Real de la Jara",
        "tipo": "planeamiento_urbanistico",
        "fecha": None,
        "fecha_publicacion": None,
        "fecha_aprob": "2026-09-03" if "3 de septiembre de 2026" in text else None,
        "url": PLANNING_URL,
        "source": "ayuntamiento",
        "origen": "portal_transparencia_planeamiento",
        "expediente": "92/2023",
        "descripcion": detail,
        "documentos": documents,
        "publication_ready": False,
        "geometry_status": "No se publica geometría de actuación vinculada al expediente.",
    }]


class ElRealDeLaJaraAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        req = Request(PLANNING_URL, headers={"User-Agent": USER_AGENT})
        from urllib.request import urlopen
        with urlopen(req, timeout=40) as response:
            raw = response.read(5_000_001)
            if len(raw) > 5_000_000:
                raise ValueError("Transparency planning page exceeds response limit")
            page = raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
        return {**self._write(Path(out_jsonl), parse_planning_page(page)), "source": PLANNING_URL,
                "publication_ready": False, "coverage": "municipal_PBOM_record"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(Path(out_jsonl), []), "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
