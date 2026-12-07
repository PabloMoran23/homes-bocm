"""Public notice board reader for the Ayuntamiento de Navia e-Ayuntamiento."""
from __future__ import annotations

import hashlib
import html as html_lib
import re
import time
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://navia.sede.e-ayuntamiento.es/informacionpublica/infopublica.action"
MUNICIPAL_PORTAL = "https://www.ayto-navia.es/"
USER_AGENT = "homes-municipio-navia/1.0"
_DMY = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_EXPEDIENTE = re.compile(r"\b(?:EXP(?:EDIENTE|TE)?\s*)?([A-Z]{2,6}/\d{4}/\d+)\b", re.I)


def _iso(value: str | None) -> str | None:
    match = _DMY.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _clean(value: str) -> str:
    return " ".join(value.split()).strip()


def _public_url(value: str) -> str:
    """Drop the server's transient session path parameter from public links."""
    return re.sub(r";jsessionid=[^/?;]+", "", value, flags=re.I)


class _ListingParser(HTMLParser):
    """Extract every row in the grouped municipal listings, without filters."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.category = ""
        self.in_h2 = False
        self.table_depth = 0
        self.row_depth = 0
        self.cell_class = ""
        self.cell_text: list[str] = []
        self.cells: dict[str, str] = {}
        self.row_link = ""
        self.in_link = False
        self.link_href = ""
        self.rows: list[dict[str, str]] = []
        self.next_page = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = (attrs_dict.get("class") or "").split()
        if tag == "h2":
            self.in_h2 = True
            self._heading = []
        elif tag == "table" and "listaPublicaciones" in classes:
            self.table_depth += 1
        elif tag == "tr" and self.table_depth:
            self.row_depth = 1
            self.cells = {}
            self.row_link = ""
        elif tag == "td" and self.row_depth:
            self.cell_class = attrs_dict.get("class") or ""
            self.cell_text = []
        elif tag == "a":
            href = attrs_dict.get("href") or ""
            title = (attrs_dict.get("aria-label") or attrs_dict.get("title") or "").lower()
            if re.search(r"siguiente|next", title) or attrs_dict.get("rel") == "next":
                self.next_page = href
            if "infopublica_ver.action" in href and self.row_depth:
                self.row_link = href
            self.in_link = True
            self.link_href = href

    def handle_data(self, data: str) -> None:
        if self.in_h2:
            self._heading.append(data)
        if self.row_depth and self.cell_class:
            self.cell_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "h2" and self.in_h2:
            self.category = _clean(" ".join(self._heading))
            self.in_h2 = False
        elif tag == "td" and self.row_depth and self.cell_class:
            self.cells[self.cell_class] = _clean(" ".join(self.cell_text))
            self.cell_class = ""
            self.cell_text = []
        elif tag == "tr" and self.row_depth:
            title = self.cells.get("listaPublicacionesDescripcion", "")
            if title and self.row_link:
                self.rows.append({
                    "titulo": title,
                    "fecha_publicacion": self.cells.get("listaPublicacionesFechaPublicacion", ""),
                    "fecha_fin": self.cells.get("listaPublicacionesFechaFin", ""),
                    "categoria": self.category,
                    "url": self.row_link,
                })
            self.row_depth = 0
        elif tag == "table" and self.table_depth:
            self.table_depth -= 1
        elif tag == "a":
            self.in_link = False


class _DetailParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_td = False
        self.td_class = ""
        self.text: list[str] = []
        self.label = ""
        self.values: dict[str, str] = {}
        self.files: list[dict[str, str]] = []
        self.file_desc = ""
        self.file_row = False
        self.file_row_desc = ""
        self.anchor_href = ""
        self.anchor_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = dict(attrs)
        classes = (data.get("class") or "").split()
        if tag == "tr":
            self.file_row = False
            self.file_row_desc = ""
        if tag == "td":
            # A few public detail pages omit </td> before </tr>. Close the
            # prior cell when the next one begins so its label/value is kept.
            if self.in_td:
                self._finish_td()
            self.in_td = True
            self.td_class = data.get("class") or ""
            self.text = []
        if tag == "a":
            self.anchor_href = data.get("href") or ""
            self.anchor_text = []

    def handle_data(self, data: str) -> None:
        if self.in_td:
            self.text.append(data)
        if self.anchor_href:
            self.anchor_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self.in_td:
            self._finish_td()
        elif tag == "a":
            if "/infopublica_descargar.action" in self.anchor_href:
                self.files.append({
                    "url": self.anchor_href,
                    "titulo": _clean(" ".join(self.anchor_text)) or self.file_row_desc or "Descargar",
                    "descripcion": self.file_row_desc,
                })
            self.anchor_href = ""
            self.anchor_text = []

    def _finish_td(self) -> None:
        text = _clean(" ".join(self.text))
        if self.td_class == "Etiqueta":
            self.label = text
        elif self.td_class == "Descripcion" and self.label:
            self.values[self.label] = text
            self.label = ""
        elif "listaFicherosDescripcion" in self.td_class:
            self.file_row_desc = text
        self.in_td = False


def parse_listing(html: str, board_url: str = BOARD_URL) -> tuple[list[dict[str, str]], str]:
    parser = _ListingParser()
    parser.feed(html)
    rows = []
    for row in parser.rows:
        row["url"] = urljoin(board_url, row["url"])
        rows.append(row)
    return rows, urljoin(board_url, parser.next_page) if parser.next_page else ""


def parse_detail(html: str) -> dict[str, Any]:
    parser = _DetailParser()
    parser.feed(html)
    vals = parser.values
    return {
        "titulo": vals.get("Título"),
        "fecha_publicacion": _iso(vals.get("Fecha Publicación")),
        "fecha_boletin": _iso(vals.get("Fecha Publicación en Boletín")),
        "fecha_fin": _iso(vals.get("Fecha Prevista Fin de la Publicación")),
        "descripcion": " | ".join(dict.fromkeys(f["descripcion"] for f in parser.files if f["descripcion"])),
        "procedimiento": vals.get("Procedimiento"),
        "adjuntos": parser.files,
    }


def _attribute(tag: str, name: str) -> str:
    match = re.search(rf"\b{re.escape(name)}\s*=\s*(['\"])(.*?)\1", tag, re.I | re.S)
    return html_lib.unescape(match.group(2)) if match else ""


def _todos_form(html: str, page_url: str) -> tuple[str, bytes] | None:
    """Submit the board's public «Todos» archive view when it is offered."""
    form_match = re.search(
        r"<form\b(?=[^>]*\bid\s*=\s*(['\"])infopublica_search\1)[^>]*>(.*?)</form>",
        html,
        re.I | re.S,
    )
    if not form_match:
        return None
    opening = form_match.group(0).split(">", 1)[0] + ">"
    action = _attribute(opening, "action")
    if not action:
        return None
    fields: dict[str, str] = {}
    for tag in re.findall(r"<input\b[^>]*>", form_match.group(2), re.I | re.S):
        name = _attribute(tag, "name")
        if name and _attribute(tag, "type").lower() == "hidden":
            fields[name] = _attribute(tag, "value")
    fields["botonTodos"] = "Todos"
    return urljoin(page_url, action), urlencode(fields).encode("utf-8")


def _record(row: dict[str, str], detail: dict[str, Any], board_url: str) -> dict[str, Any]:
    source_url = _public_url(row["url"])
    doc_id = (re.search(r"[?&]id=(\d+)", source_url) or [None, ""])[1]
    title = detail.get("titulo") or row["titulo"]
    expediente_match = _EXPEDIENTE.search(title)
    return {
        "id": f"navia-sede-{doc_id or hashlib.sha256(source_url.encode()).hexdigest()[:20]}",
        "fuente": "navia_sede",
        "sede": urlparse(board_url).netloc,
        "documento_id": doc_id or None,
        "url": source_url,
        "url_tablon": board_url,
        "titulo": title,
        "fecha_publicacion": detail.get("fecha_publicacion") or _iso(row.get("fecha_publicacion")),
        "fecha_boletin": detail.get("fecha_boletin"),
        "fecha_fin": detail.get("fecha_fin") or _iso(row.get("fecha_fin")),
        "expediente": expediente_match.group(1) if expediente_match else None,
        "categoria": row.get("categoria") or None,
        "procedimiento": detail.get("procedimiento"),
        "descripcion": detail.get("descripcion") or None,
        "adjuntos": [
            {**file, "url": _public_url(urljoin(board_url, file["url"]))}
            for file in detail.get("adjuntos", [])
        ],
    }


class NaviaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or MUNICIPAL_PORTAL)
        self.timeout = float(self.config.get("timeout", 45))
        self.delay_s = float(self.config.get("request_delay_s", 0.05))

    def _fetch(self, url: str) -> str:
        request = Request(url, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=self.timeout) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError(f"Navia page exceeds 2 MB: {url}")
            return body.decode(response.headers.get_content_charset() or "iso-8859-15", "replace")

    def _fetch_post(self, url: str, data: bytes, referer: str) -> str:
        request = Request(
            url,
            data=data,
            headers={
                "User-Agent": self.config.get("user_agent", USER_AGENT),
                "Referer": referer,
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        with urlopen(request, timeout=self.timeout) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError(f"Navia page exceeds 2 MB: {url}")
            return body.decode(response.headers.get_content_charset() or "iso-8859-15", "replace")

    def read_anuncios(self, board_url: str) -> BoardResult:
        pending = [board_url]
        visited: set[str] = set()
        by_id: dict[str, dict[str, Any]] = {}
        truncated = False
        page_count = 0
        clicks = 0
        while pending:
            page_url = pending.pop(0)
            if page_url in visited:
                truncated = True
                break
            visited.add(page_url)
            page_count += 1
            try:
                listing_html = self._fetch(page_url)
            except Exception:
                if page_count == 1:
                    raise
                truncated = True
                break
            rows, next_page = parse_listing(listing_html, page_url)
            if not rows:
                raise ValueError(f"Navia page is not a populated notice listing: {page_url}")
            # The board explicitly offers a «Todos» view as its public archive
            # control. Prefer that returned union and flag a failed archive read.
            todos = _todos_form(listing_html, page_url)
            if todos:
                try:
                    all_html = self._fetch_post(todos[0], todos[1], page_url)
                    all_rows, all_next = parse_listing(all_html, todos[0])
                    if not all_rows:
                        raise ValueError("Navia Todos view returned no notice rows")
                    rows = all_rows
                    next_page = all_next or next_page
                    clicks += 1
                except Exception:
                    truncated = True
            if next_page:
                if next_page in visited or next_page in pending:
                    truncated = True
                    break
                pending.append(next_page)
            for row in rows:
                try:
                    if self.delay_s:
                        time.sleep(self.delay_s)
                    detail_html = self._fetch(row["url"])
                    detail = parse_detail(detail_html)
                    record = _record(row, detail, board_url)
                    by_id.setdefault(record["id"], record)
                except Exception:
                    truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks + page_count - 1, truncated=truncated)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
