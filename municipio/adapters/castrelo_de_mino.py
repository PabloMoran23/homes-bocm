"""Read Castrelo de Miño's public notice board and SIOTUGA planning index."""
from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://castrelo.sedelectronica.gal/board/"
PLANNING_URL = (
    "https://siotuga.xunta.gal/siotuga/inventario.php?"
    "token=2cb473e669c39c41b32f41c8c121ba85&lang=es_ES&idconcello=32022"
)
PLANNING_ROOT = "https://siotuga.xunta.gal/siotuga/"
USER_AGENT = "homes-municipio-castrelo-de-mino/1.0"
MAX_BOARD_PAGES = 100


def _iso_date(value: str | None) -> str | None:
    value = (value or "").strip()
    if not value:
        return None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


class _BoardParser(HTMLParser):
    """Extract the public board table without depending on site scripts."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, Any]] = []
        self.next_links: list[str] = []
        self.has_board = False
        self.empty_confirmed = False
        self._row: dict[str, Any] | None = None
        self._cell: str | None = None
        self._cell_text: list[str] = []
        self._anchor: dict[str, str] | None = None
        self._anchor_text: list[str] = []
        self._empty_text = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key: value or "" for key, value in attrs}
        classes = set(attrs_dict.get("class", "").split())
        if tag == "table" and "AdvertisementBoardListPanel" in classes:
            self.has_board = True
        if tag == "tr" and "headers" not in classes and "emptyRow" not in classes:
            self._row = {"fields": {}, "links": []}
        if tag == "td" and self._row is not None:
            self._cell = next((name for name in attrs_dict.get("class", "").split() if name.startswith("class_")), None)
            self._cell_text = []
        if tag == "a":
            self._anchor = attrs_dict
            self._anchor_text = []
        if tag == "a" and attrs_dict.get("rel", "").lower() == "next":
            if attrs_dict.get("href"):
                self.next_links.append(attrs_dict["href"])
        if tag in ("a", "button") and any(k in classes for k in ("pagination-next", "next", "page-next")):
            if attrs_dict.get("href"):
                self.next_links.append(attrs_dict["href"])
        if "emptyTable" in classes or "emptyRow" in classes:
            self._empty_text = True

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell_text.append(data)
        if self._anchor is not None:
            self._anchor_text.append(data)
        if re.search(r"non se atoparon elementos|no se han encontrado elementos", data, re.I):
            self.empty_confirmed = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor is not None:
            label = " ".join("".join(self._anchor_text).split())
            href = self._anchor.get("href", "")
            if self._row is not None and href:
                self._row["links"].append({"titulo": label, "href": href})
            if href and re.search(r"siguiente|seguinte|next|más|mais", label, re.I):
                self.next_links.append(href)
            self._anchor = None
            self._anchor_text = []
        if tag == "td" and self._row is not None and self._cell:
            self._row["fields"][self._cell] = " ".join("".join(self._cell_text).split())
            self._cell = None
            self._cell_text = []
        if tag == "tr" and self._row is not None:
            fields = self._row["fields"]
            if fields.get("class_name"):
                self.rows.append(self._row)
            self._row = None


def parse_board_page(page: str, page_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], list[str], bool, bool]:
    parser = _BoardParser()
    parser.feed(page)
    rows: list[dict[str, Any]] = []
    for row in parser.rows:
        fields = row["fields"]
        document_link = next(
            (link for link in row["links"] if "/preview-document/" in link.get("href", "")),
            None,
        )
        document_url = urljoin(page_url, document_link["href"]) if document_link else page_url
        document_id_match = re.search(r"/preview-document/([0-9a-f-]{36})(?:$|[?#])", document_url, re.I)
        document_id = document_id_match.group(1).lower() if document_id_match else None
        title = fields.get("class_name", "").strip()
        expediente = fields.get("class_folderCode", "").strip() or None
        publication_date = _iso_date(fields.get("class_dateFrom"))
        if not publication_date:
            publication_date = _iso_date(fields.get("class_startDate"))
        stable_key = document_id or "|".join((expediente or "", title, publication_date or ""))
        identity = hashlib.sha256(f"castrelo.sedelectronica.gal|{stable_key}".encode()).hexdigest()[:20]
        description = fields.get("class_description", "").strip() or None
        row_data: dict[str, Any] = {
            "id": f"castrelo-sede-{identity}",
            "fuente": "sede_castrelo_de_mino",
            "sede": "castrelo.sedelectronica.gal",
            "documento_id": document_id,
            "url": document_url,
            "titulo": title,
            "expediente": expediente,
            "procedimiento": fields.get("class_folderName", "").strip() or None,
            "categoria": fields.get("class_boardCategory", "").strip() or None,
            "descripcion": description,
            "fecha_publicacion": publication_date,
            "fecha_fin": _iso_date(fields.get("class_endDate") or fields.get("class_dateTo")),
        }
        if document_link:
            row_data["adjuntos"] = [{"titulo": document_link.get("titulo") or title, "url": document_url}]
        rows.append(row_data)
    return rows, parser.next_links, parser.has_board, parser.empty_confirmed


def _fetch_text(request: urllib.request.Request, opener: Any | None = None, timeout: float = 30) -> str:
    response = opener.open(request, timeout=timeout) if opener is not None else urllib.request.urlopen(request, timeout=timeout)
    raw = response.read(4_000_001)
    if len(raw) > 4_000_000:
        raise ValueError("Board response exceeds 4 MB")
    charset = response.headers.get_content_charset() if getattr(response, "headers", None) else None
    return raw.decode(charset or "utf-8", "replace")


def read_board(
    board_url: str,
    *,
    fetch: Callable[[urllib.request.Request], str] | None = None,
    max_pages: int = MAX_BOARD_PAGES,
) -> BoardResult:
    """Read all rows and follow explicit public pagination links, if present."""
    jar = CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    if fetch is None:
        fetch = lambda request: _fetch_text(request, opener=opener)
    first_url = board_url
    page_url = first_url
    visited: set[str] = set()
    rows_by_id: dict[str, dict[str, Any]] = {}
    clicks = 0
    truncated = False
    while page_url:
        if page_url in visited:
            truncated = True
            break
        if clicks >= max_pages:
            truncated = True
            break
        visited.add(page_url)
        request = urllib.request.Request(page_url, headers={"User-Agent": USER_AGENT})
        try:
            body = fetch(request)
        except Exception:
            if not visited or clicks == 0:
                raise
            truncated = True
            break
        rows, next_links, has_board, empty_confirmed = parse_board_page(body, page_url)
        if not has_board:
            raise ValueError(f"{page_url}: response is not the municipal notice board")
        if not rows and not empty_confirmed and clicks == 0:
            raise ValueError(f"{page_url}: board did not confirm an empty list")
        for row in rows:
            rows_by_id.setdefault(row["id"], row)
        next_url = urljoin(page_url, next_links[0]) if next_links else None
        if next_url and next_url in visited:
            truncated = True
            break
        page_url = next_url
        if page_url:
            clicks += 1
    # Each public notice page embeds its signed, directly downloadable PDF.
    # Reuse the board session because the PDF route is session-bound.
    for row in rows_by_id.values():
        document_url = row.get("url")
        if not document_url or "/preview-document/" not in document_url:
            continue
        try:
            detail = fetch(urllib.request.Request(document_url, headers={"User-Agent": USER_AGENT}))
        except Exception:
            continue
        match = re.search(r'<iframe[^>]+src=["\']([^"\']+\.pdf(?:\?[^"\']*)?)["\']', detail, re.I)
        if match:
            pdf_url = urljoin(document_url, html.unescape(match.group(1)))
            row.setdefault("adjuntos", []).append({"titulo": row.get("titulo") or "Documento PDF", "url": pdf_url})
        created = re.search(
            r"Data de creación\s*</dt>\s*<dd[^>]*>\s*(\d{1,2})-([A-Za-zÁÉÍÓÚáéíóú]+)-(\d{4})",
            detail,
            re.I,
        )
        if created:
            months = {"xan": 1, "feb": 2, "mar": 3, "abr": 4, "mai": 5, "xuñ": 6,
                      "xul": 7, "ago": 8, "set": 9, "out": 10, "nov": 11, "dec": 12}
            month_name = created.group(2).lower()[:3]
            if month_name in months:
                try:
                    row["fecha_creacion"] = datetime(int(created.group(3)), months[month_name], int(created.group(1))).date().isoformat()
                except ValueError:
                    pass
    return BoardResult(board_url=board_url, anuncios=list(rows_by_id.values()), clicks=clicks, truncated=truncated)


def parse_planning_json(payload: str, list_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    records = json.loads(payload)
    if records is None:
        return []
    if not isinstance(records, list):
        raise ValueError("SIOTUGA returned an unexpected planning payload")
    output: list[dict[str, Any]] = []
    for record in records:
        if not isinstance(record, dict) or not record.get("id"):
            raise ValueError("SIOTUGA planning record lacks its stable document ID")
        key = str(record["id"])
        output.append({
            "id": f"castrelo-siotuga-{key}",
            "municipio": "Castrelo de Miño",
            "codigo_ine": "32022",
            "titulo": str(record.get("docnome") or record.get("figura") or "Planeamiento urbanístico"),
            "tipo": str(record.get("figura") or "planeamiento urbanístico"),
            "fase": "aprobación definitiva" if record.get("fechaaddef") else None,
            "fecha": None,
            "fecha_aprob": _iso_date(record.get("fechaaddef")),
            "fecha_publicacion": _iso_date(record.get("fechabop")),
            "fecha_dog": _iso_date(record.get("fechadog")),
            "url": list_url,
            "url_documento": list_url,
            "id_siotuga": key,
            "source": "xunta_siOTUGA",
            "origen": "inventario_planeamiento_municipal",
            "descripcion": record.get("incidencias_iuris"),
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "SIOTUGA inventory record does not provide verified project geometry",
        })
    return output


class CastreloDeMinoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.castrelo.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def _planning_records(self) -> list[dict[str, Any]]:
        jar = CookieJar()
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        request = urllib.request.Request(PLANNING_URL, headers={"User-Agent": USER_AGENT})
        page = _fetch_text(request, opener=opener)
        token_match = re.search(r"id=['\"]token['\"]\s+name=['\"]token['\"]\s+value=['\"]([^'\"]+)", page)
        if not token_match:
            raise ValueError("SIOTUGA page did not expose its public query token")
        token = token_match.group(1)
        output: dict[str, dict[str, Any]] = {}
        # SIOTUGA's official municipality inventory separates general plans,
        # development plans, historic plans and rural-settlement boundaries.
        for class_id in ("14", "13", "16", "18"):
            endpoint = urljoin(PLANNING_ROOT, "assets/inventario/query_document.php")
            data = urllib.parse.urlencode({"id": "32022", "token": token, "idclase": class_id}).encode()
            req = urllib.request.Request(
                endpoint,
                data=data,
                headers={"User-Agent": USER_AGENT, "Content-Type": "application/x-www-form-urlencoded", "Referer": PLANNING_URL},
            )
            payload = _fetch_text(req, opener=opener)
            if payload.strip() == "tokenIncorrecto script aborted":
                raise ValueError("SIOTUGA rejected its public query token")
            for record in parse_planning_json(payload):
                output.setdefault(record["id"], record)
        return list(output.values())

    @staticmethod
    def _write_rows(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning_records()
        return {**self._write_rows(out_jsonl, rows), "source": PLANNING_URL, "coverage": "municipal_SIOTUGA_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_rows(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
