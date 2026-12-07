"""Vélez-Blanco official notice board and planning adapter.

The municipal CMS is hosted by Diputación de Almería.  Its current public
records are mirrored by the Diputación's Notes view, which is readable even
when the municipal XSP pages reject direct automated requests.
"""
from __future__ import annotations

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html.parser import HTMLParser
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.error import URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_HOME = "https://www.velezblanco.es/Servicios/cmsdipro/index.nsf/tablon_view.xsp?p=VelezBlanco"
ACTIVE_VIEW = (
    "https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/"
    "VporEntidadCategoria?OpenView&Start=1&Count=5000&ExpandView&"
    "RestrictToCategory=Ayuntamiento+de+Velez+Blanco"
)
ARCHIVE_VIEW = (
    "https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/"
    "VporEntidadCategoria/?OpenView&Count=5000&"
    "RestrictToCategory=Ayuntamiento+de+Velez+Blanco"
)
PGOU_SOURCE = (
    "https://www.velezblanco.es/Servicios/cmsdipro/index.nsf/tablon.xsp?"
    "documentId=9AD4599A8BC7A5DFC125712C005DAA5D&p=VelezBlanco"
)
USER_AGENT = "homes-municipio-velez-blanco/1.0"
MAX_LIST_PAGES = 80
DETAIL_WORKERS = 8
MAX_RESPONSE_BYTES = 2_500_000

_DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_ISO_DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
_UNID = re.compile(r"/([0-9a-f]{32})(?:\?|$)", re.I)


class _BoardParser(HTMLParser):
    """Extract document rows and pagination links from the Domino list view."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_row = False
        self.row_class = ""
        self.row_depth = 0
        self.row_html: list[str] = []
        self.rows: list[str] = []
        self.link_stack: list[dict[str, Any]] = []
        self.links: list[tuple[str, str]] = []
        self._tag_stack: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {k: v or "" for k, v in attrs}
        if tag == "tr" and not self.in_row and "domino-viewentry" in attrs_dict.get("class", "").split():
            self.in_row, self.row_class, self.row_depth = True, attrs_dict.get("class", ""), 1
            self.row_html = [self.get_starttag_text()]
        elif tag == "tr" and self.in_row:
            self.row_depth += 1
            self.row_html.append(self.get_starttag_text())
        elif self.in_row:
            self.row_html.append(self.get_starttag_text())
        if tag == "a":
            self.link_stack.append({"href": attrs_dict.get("href", ""), "text": []})
        if self._tag_stack and self._tag_stack[-1] == "a" and tag == "br":
            self._tag_stack[-1] = "a"
        self._tag_stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if self.in_row:
            self.row_html.append(f"</{tag}>")
        if tag == "a" and self.link_stack:
            link = self.link_stack.pop()
            self.links.append((link["href"], " ".join("".join(link["text"]).split())))
            if self.link_stack:
                self.link_stack[-1]["text"].append(" ".join(link["text"]))
        if tag == "tr" and self.in_row:
            self.row_depth -= 1
            if self.row_depth == 0:
                self.rows.append("".join(self.row_html))
                self.in_row = False
        if self._tag_stack:
            self._tag_stack.pop()

    def handle_data(self, data: str) -> None:
        if self.in_row:
            self.row_html.append(data)
        for link in self.link_stack:
            link["text"].append(data)


def _text(markup: str) -> str:
    # Strip tags with an HTML parser, preserving visible text.
    class Text(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.parts: list[str] = []

        def handle_data(self, data: str) -> None:
            self.parts.append(data)

    clean = Text()
    clean.feed(markup)
    return " ".join("".join(clean.parts).split())


def _published_date(text: str) -> str | None:
    iso = _ISO_DATE.search(text)
    if iso:
        try:
            return date.fromisoformat(iso.group(1)).isoformat()
        except ValueError:
            return None
    # The Notes board renders its explicit “Publicado” value as MM/DD/YYYY.
    marker = re.search(r"Publicado\s*:\s*" + _DATE.pattern, text, re.I)
    if not marker:
        return None
    month, day, year = (int(part) for part in marker.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_list_page(markup: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Return notice links and the official Domino next-page URL."""
    parser = _BoardParser()
    parser.feed(markup)
    records: list[dict[str, Any]] = []
    for row in parser.rows:
        row_parser = _BoardParser()
        row_parser.feed(row)
        document = next(
            ((href, label) for href, label in row_parser.links if "OpenDocument" in href),
            None,
        )
        if not document:
            continue
        href, title = document
        document_url = urljoin(page_url, href)
        match = _UNID.search(document_url)
        if not match or not title:
            continue
        records.append({
            "document_id": match.group(1).lower(),
            "url": document_url,
            "titulo": title,
            "fuente": "dipalme_tablon_velez_blanco",
        })

    next_page = None
    for href, label in parser.links:
        if label.lower() == "next" and href:
            next_page = urljoin(page_url, href)
            break
    return records, next_page


def parse_notice_page(markup: str, notice: dict[str, Any]) -> dict[str, Any]:
    """Enrich a board row from its source record page."""
    visible = _text(markup)
    # Preserve the source's exact title where it is visible; a document page
    # normally repeats the listing title in its category breadcrumb.
    title = notice["titulo"]
    class Fields(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.values: dict[str, str] = {}

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            if tag.lower() == "input":
                fields = {key: value or "" for key, value in attrs}
                if fields.get("name"):
                    self.values[fields["name"]] = fields.get("value", "")

    fields = Fields()
    fields.feed(markup)
    breadcrumbs = re.findall(r"(?:Alcaldía|Normas|Territorio|Empleo Público|Pleno|Secretaría|Personal)", visible, re.I)
    category = None
    procedure = None
    heading = re.search(r"Publicado\s*:\s*\d{1,2}/\d{1,2}/\d{4}\s*(.*?)\s*Adjunto", visible, re.I)
    if heading:
        crumb = heading.group(1).strip(" -|\n")
        if crumb:
            parts = [part.strip() for part in crumb.split("-") if part.strip()]
            if parts:
                category = parts[0]
                if len(parts) > 1:
                    procedure = " - ".join(parts[1:-1] or parts[1:])
    if category is None and breadcrumbs:
        category = breadcrumbs[0]
    publication = _published_date(visible)
    since = fields.values.get("desde", "")
    if re.fullmatch(r"\d{8}", since):
        try:
            publication = date(int(since[:4]), int(since[4:6]), int(since[6:])).isoformat()
        except ValueError:
            pass

    category = fields.values.get("categoria_1") or category
    procedure = fields.values.get("categoria_2") or procedure
    category_3 = fields.values.get("categoria_3") or None
    expediente = fields.values.get("expediente") or None

    description = None
    notice_marker = re.search(
        r"<div\b[^>]*>\s*<b\b[^>]*>\s*<u\b[^>]*>.*?"
        r"A\s*N\s*U\s*N\s*C\s*I\s*O\b.*?</u>\s*</b>\s*</div>"
        r"(.*?)(?=<table\s+id=[\"']attachments[\"'])",
        markup,
        re.I | re.S,
    )
    if notice_marker:
        description = _text(unescape(notice_marker.group(1))) or None

    # Domino renders each attachment twice (filename and “[descargar]”); retain
    # one source URL and prefer the filename label.
    link_titles = re.findall(
        r'<a\b[^>]*href=["\']([^"\']*/anexos\.nsf/[^"\']*\$file/[^"\']*)["\'][^>]*>(.*?)</a>',
        markup,
        re.I | re.S,
    )
    attachment_rows: dict[str, dict[str, Any]] = {}
    for href, label in link_titles:
        label = _text(label)
        attachment_url = urljoin(notice["url"], href)
        current = attachment_rows.get(attachment_url)
        if current is None or label.lower() != "[descargar]":
            attachment_rows[attachment_url] = {"titulo": label or None, "url": attachment_url}

    record = {
        **notice,
        "id": f"velez-blanco-dipalme-{notice['document_id']}",
        "fecha_publicacion": publication,
        "fecha_fin": None,
        "categoria": category,
        "categoria_original": category,
        "procedimiento": procedure,
        "descripcion": description,
        "categoria_3": category_3,
        "adjuntos": list(attachment_rows.values()),
    }
    # Keep useful short source text (such as an expediente) when available.
    if expediente:
        record["expediente"] = expediente
    else:
        expediente_match = re.search(r"(?:Expediente|Expte\.?|Referencia)\s*:?\s*([\w./-]+)", visible, re.I)
        if expediente_match:
            record["expediente"] = expediente_match.group(1)
    return record


def _fetch(url: str, *, timeout: float = 35, opener=None) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    if opener:
        response = opener(request, timeout=timeout)
    else:
        # The municipal virtual host currently presents a mismatched TLS
        # certificate; capture uses the verified Diputación mirror instead.
        response = urlopen(request, timeout=timeout)
    with response as page:
        body = page.read(MAX_RESPONSE_BYTES + 1)
        if len(body) > MAX_RESPONSE_BYTES:
            raise ValueError(f"respuesta supera {MAX_RESPONSE_BYTES} bytes: {url}")
        return body.decode(page.headers.get_content_charset() or "utf-8", "replace")


def _rejected(markup: str) -> bool:
    return "Request Rejected" in markup or "La URL solicitada fue rechazada" in markup


def read_board(
    board_url: str,
    *,
    fetch: Callable[[str], str] = _fetch,
    sleep: Callable[[float], None] = time.sleep,
    request_delay: float = 0.08,
    include_archive: bool = True,
) -> BoardResult:
    """Read all current notices and the advertised public archive if reachable."""
    rows_by_id: dict[str, dict[str, Any]] = {}
    pages_visited = 0
    truncated = False
    current_url = ACTIVE_VIEW
    seen_pages: set[str] = set()
    try:
        while current_url:
            if current_url in seen_pages:
                # The Domino final page repeats its own Next link as a terminal marker.
                break
            if pages_visited >= MAX_LIST_PAGES:
                truncated = True
                break
            seen_pages.add(current_url)
            if pages_visited:
                sleep(request_delay)
            page = fetch(current_url)
            pages_visited += 1
            if _rejected(page):
                raise ValueError(f"acceso denegado en la lista municipal: {current_url}")
            page_rows, next_url = parse_list_page(page, current_url)
            if not page_rows:
                if pages_visited == 1:
                    raise ValueError(f"respuesta sin registros de tablón: {current_url}")
            for row in page_rows:
                rows_by_id.setdefault(row["document_id"], row)
            if not next_url or next_url == current_url or next_url in seen_pages:
                break
            current_url = next_url
        else:
            truncated = True
    except Exception:
        raise

    enriched: dict[str, dict[str, Any]] = {}

    def enrich(row: dict[str, Any]) -> tuple[str, dict[str, Any], bool]:
        try:
            page = fetch(row["url"])
            if _rejected(page):
                raise ValueError("registro rechazado")
            return row["document_id"], parse_notice_page(page, row), False
        except Exception:
            # Keep the listed record even if its detail page is temporarily unavailable.
            return row["document_id"], {
                **row,
                "id": f"velez-blanco-dipalme-{row['document_id']}",
                "fecha_publicacion": None,
                "fecha_fin": None,
                "categoria": None,
                "categoria_original": None,
                "procedimiento": None,
                "descripcion": None,
                "adjuntos": [],
            }, True

    with ThreadPoolExecutor(max_workers=DETAIL_WORKERS) as pool:
        for identifier, record, failed in pool.map(enrich, rows_by_id.values()):
            enriched[identifier] = record
            truncated = truncated or failed

    archive_page_count = 0
    if include_archive:
        archive_rows_by_id: dict[str, dict[str, Any]] = {}
        archive_seen: set[str] = set()
        archive_url: str | None = ARCHIVE_VIEW
        try:
            while archive_url:
                if archive_url in archive_seen:
                    break
                if archive_page_count >= MAX_LIST_PAGES:
                    truncated = True
                    break
                archive_seen.add(archive_url)
                sleep(request_delay)
                archive_markup = fetch(archive_url)
                archive_page_count += 1
                if _rejected(archive_markup):
                    truncated = True
                    break
                archive_page_rows, archive_next = parse_list_page(archive_markup, archive_url)
                if not archive_page_rows and archive_page_count == 1:
                    # The site offers a public archive; an unconfirmed empty
                    # response must not be interpreted as a complete snapshot.
                    truncated = True
                for row in archive_page_rows:
                    archive_rows_by_id.setdefault(row["document_id"], row)
                if not archive_next or archive_next == archive_url or archive_next in archive_seen:
                    break
                archive_url = archive_next
        except Exception:
            truncated = True

        archive_detail_rows = [
            row for doc_id, row in archive_rows_by_id.items() if doc_id not in enriched
        ]
        with ThreadPoolExecutor(max_workers=DETAIL_WORKERS) as pool:
            for identifier, record, failed in pool.map(enrich, archive_detail_rows):
                enriched[identifier] = record
                truncated = truncated or failed

    return BoardResult(
        board_url=board_url,
        anuncios=list(enriched.values()),
        clicks=max(0, pages_visited - 1) + max(0, archive_page_count - 1),
        truncated=truncated,
    )


class VelezBlancoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.velezblanco.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # The official Normas > Planeamiento Urbanístico feed exposes the
        # adopted municipal PGOU as its verified current-plan record.
        row = {
            "id": "velez-blanco-proyecto-pgou-2006",
            "municipio": "Vélez-Blanco",
            "codigo_ine": "04098",
            "titulo": "Plan General de Ordenación Urbanística de Vélez-Blanco (Almería)",
            "tipo": "PGOU",
            "fase": "aprobación definitiva",
            "fecha": None,
            "fecha_publicacion": "2006-03-09",
            "fecha_aprob": "2006-01-23",
            "url": PGOU_SOURCE,
            "url_documento": PGOU_SOURCE,
            "source": "ayuntamiento",
            "origen": "normas_planeamiento_urbanistico",
            "descripcion": "Planeamiento general municipal publicado en la categoría oficial Normas > Planeamiento Urbanístico.",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registro oficial del PGOU no aporta geometría descargable verificada.",
        }
        return {**self._write(out_jsonl, [row]), "source": PGOU_SOURCE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"status": "disabled", "reason": "No se ha verificado un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
