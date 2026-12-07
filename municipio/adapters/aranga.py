"""Public notice capture for Aranga's e-sede and official municipal archive."""
from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.parse
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sede.aranga.gal/sxc/gl/informacion/tablon/"
ARCHIVE = "https://aranga.gal/categoria/taboleiro-de-anuncios/"
PXOM = "https://aranga.gal/pxom/"
UA = "homes-municipio-aranga/1.0"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_ATTR = re.compile(r"([\w:-]+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))")


def _attrs(fragment: str) -> dict[str, str]:
    return {m.group(1): next(m.group(i) for i in (2, 3, 4) if m.group(i) is not None)
            for m in _ATTR.finditer(fragment)}


def _iso(value: str | None) -> str | None:
    m = _DMY.match((value or "").strip())
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError:
        return None


def _text(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", value))).strip()


class _SedeParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items: list[dict[str, Any]] = []
        self.current: dict[str, Any] | None = None
        self.tag_stack: list[str] = []
        self.link: dict[str, str] | None = None
        self.link_text: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "div" and "noticia" in a.get("class", "").split():
            self.current = {"department": "", "fecha_publicacion": None, "titulo": "", "url": ""}
        if self.current is not None:
            self.tag_stack.append(tag)
            if tag == "a":
                self.link, self.link_text = a, []
            if tag == "p" and "fecha" in a.get("class", "").split():
                self._field = "date"
            elif tag == "p":
                self._field = "title"
            elif tag == "h3":
                self._field = "department"

    def handle_data(self, data):
        if self.current is None:
            return
        tag = self.tag_stack[-1] if self.tag_stack else ""
        if tag == "a" and self.link is not None:
            self.link_text.append(data)
        else:
            field = getattr(self, "_field", None)
            if field == "date":
                self.current["fecha_publicacion"] = _iso(data)
                self._field = None
            elif field in ("title", "department"):
                self.current[field] = (self.current.get(field) or "") + data

    def handle_endtag(self, tag):
        if self.current is None:
            return
        if tag == "a" and self.link is not None:
            href = self.link.get("href", "")
            self.current["url"] = urljoin(BOARD, href)
            self.link = None
        if self.tag_stack:
            try:
                self.tag_stack.reverse()
                self.tag_stack.remove(tag)
                self.tag_stack.reverse()
            except ValueError:
                pass
        # A notice ends when its container closes. HTMLParser has no class in
        # handle_endtag, so the structural parser closes at each article start;
        # records are finalized by the caller's div-boundary splitter.


def parse_sede_list(page: str, list_url: str = BOARD) -> list[dict[str, Any]]:
    """Parse all notice cards returned by the e-sede date query."""
    cards = re.findall(r'<div class="noticia\b[^>]*>.*?</div>', page, re.I | re.S)
    records: list[dict[str, Any]] = []
    for card in cards:
        link = re.search(r'<h3[^>]*>\s*<a\b([^>]*)>(.*?)</a>', card, re.I | re.S)
        title = re.search(r'<p(?![^>]*class="fecha")[^>]*>(.*?)</p>', re.sub(r'<h3.*?</h3>', '', card, flags=re.I | re.S), re.I | re.S)
        date_match = re.search(r'<p class="fecha">(.*?)</p>', card, re.I | re.S)
        if not link or not title:
            continue
        attrs = _attrs(link[1])
        department = _text(link[2])
        notice_title = _text(title[1])
        href = urljoin(list_url, html.unescape(attrs.get("href", "")))
        if not notice_title or not href:
            continue
        records.append({
            "id": "aranga-sede-" + hashlib.sha256(href.encode()).hexdigest()[:20],
            "fuente": "sede_aranga", "sede": "sede.aranga.gal", "url": href,
            "source_page": list_url, "titulo": notice_title,
            "fecha_publicacion": _iso(_text(date_match[1]) if date_match else None),
            "categoria": "Taboleiro de anuncios", "procedimiento": department or None,
            "descripcion": None, "departamento": department or None,
            "expediente": re.search(r"ANUNCIO_PROG_[^./]+", href).group(0) if "ANUNCIO_PROG_" in href else None,
            "adjuntos": [],
        })
    return records


def enrich_sede_detail(record: dict[str, Any], page: str) -> dict[str, Any]:
    """Preserve published attachments and metadata exposed by notice detail."""
    attachments = []
    for a in re.finditer(r'<a\b([^>]*href=[^>]+)>(.*?)</a>', page, re.I | re.S):
        attrs = _attrs(a[1])
        href = html.unescape(attrs.get("href", ""))
        if "/recursos/downloads/Tablon/" in href:
            attachments.append({"titulo": _text(a[2]), "url": urljoin(record["url"], href)})
    if attachments:
        record["adjuntos"] = attachments
    return record


def parse_wp_archive(page: str, page_url: str = ARCHIVE) -> tuple[list[dict[str, Any]], str | None]:
    """Parse archive articles and return the next official pagination URL."""
    records = []
    for article in re.findall(r"<article\b.*?</article>", page, re.I | re.S):
        title_match = re.search(r'<h2[^>]*>\s*<a\b([^>]*)>(.*?)</a>', article, re.I | re.S)
        if not title_match:
            continue
        attrs = _attrs(title_match[1])
        link = urljoin(page_url, html.unescape(attrs.get("href", "")))
        title = _text(title_match[2])
        date_match = re.search(r'<span class="right ova-meta-general">(\d{1,2}/\d{1,2}/\d{4})</span>', article, re.I)
        excerpt_match = re.search(r'<div class="post-excerpt[^>]*>(.*?)</div>\s*</div>', article, re.I | re.S)
        excerpt = _text(excerpt_match[1]) if excerpt_match else None
        records.append({
            "id": "aranga-web-" + hashlib.sha256(link.encode()).hexdigest()[:20],
            "fuente": "web_aranga", "sede": "aranga.gal", "url": link,
            "source_page": page_url, "titulo": title,
            "fecha_publicacion": _iso(date_match[1]) if date_match else None,
            "categoria": "Taboleiro de anuncios", "procedimiento": None,
            "descripcion": excerpt or None, "expediente": None, "adjuntos": [],
        })
    next_page = None
    for match in re.finditer(r'<a\b([^>]*href=[^>]+)>(.*?)</a>', page, re.I | re.S):
        label = _text(match[2]).lower()
        if label in {"older posts", "entradas antiguas", "seguinte", "next", "→", "»"}:
            attrs = _attrs(match[1])
            candidate = urljoin(page_url, html.unescape(attrs.get("href", "")))
            if "/page/" in candidate:
                next_page = candidate
    if next_page is None:
        nums = [int(x) for x in re.findall(r'/page/(\d+)/', page)]
        current = int(re.search(r'/page/(\d+)/', page_url).group(1)) if re.search(r'/page/(\d+)/', page_url) else 1
        if nums and current < max(nums):
            next_page = urljoin(page_url, f"/categoria/taboleiro-de-anuncios/page/{current + 1}/")
    return records, next_page


def _fetch(url: str, *, data: bytes | None = None, timeout: int = 45) -> str:
    request = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded"} if data is not None else {"User-Agent": UA})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read(4_000_001)
        if len(body) > 4_000_000:
            raise ValueError(f"Respuesta demasiado grande: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


def read_aranga_anuncios(board_url: str = BOARD, *, fetch=_fetch, max_archive_pages: int = 1000) -> BoardResult:
    """Read the complete public e-sede date-search result and municipal archive."""
    today = date.today().strftime("%d/%m/%Y")
    form = urllib.parse.urlencode({"startDate": "01/01/1900", "endDate": today, "query": "", "search": "search"}).encode()
    first = fetch(board_url, data=form)
    sede_records = parse_sede_list(first, board_url)
    if not re.search(r"resultados atopados|Amósanse os 100 anuncios", first, re.I):
        raise RuntimeError(f"No se reconoce el tablón público de Aranga: {board_url}")
    truncated = False
    # Detail pages expose files and publication receipts. One failed detail is
    # recorded as a coverage gap, while all available notices are still emitted.
    for record in sede_records:
        try:
            record = enrich_sede_detail(record, fetch(record["url"]))
        except Exception:
            truncated = True

    web_records: list[dict[str, Any]] = []
    visited: set[str] = set()
    current: str | None = ARCHIVE
    while current and len(visited) < max_archive_pages:
        if current in visited:
            truncated = True
            break
        visited.add(current)
        try:
            page = fetch(current)
        except Exception:
            truncated = True
            break
        records, next_page = parse_wp_archive(page, current)
        if not records:
            truncated = True
            break
        web_records.extend(records)
        current = next_page
    if current:
        truncated = True
    # Deduplicate exact canonical source pages while keeping distinct official
    # publications with different canonical URLs.
    by_url: dict[str, dict[str, Any]] = {}
    for row in sede_records + web_records:
        key = row["url"].split("#", 1)[0].rstrip("/")
        by_url.setdefault(key, row)
    return BoardResult(board_url=board_url, anuncios=list(by_url.values()), clicks=max(0, len(visited) - 1), truncated=truncated)


class ArangaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://aranga.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_aranga_anuncios(board_url)

    def _planning(self, out_jsonl: Path) -> dict[str, Any]:
        row = {
            "id": "aranga-pxom-sund-i3-mod-2021", "municipio": "Aranga", "codigo_ine": "15003",
            "titulo": "Modificación puntual do PXOM para clasificación de solo urbanizable industrial SUND I3",
            "tipo": "planeamiento", "fase": "aprobación definitiva", "fecha": None,
            "fecha_aprob": "2021-02-10", "fecha_publicacion": None, "url": PXOM,
            "url_documento": "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/ARANGA/documents/27905no001.pdf",
            "source": "ayuntamiento", "origen": "planeamiento_municipal", "descripcion": "Modificación puntual aprobada definitivamente por la Xunta; la página municipal enlaza el plan y sus documentos.",
            "lat": None, "lon": None, "geometry": None, "publication_ready": False,
            "geometry_status": "El feed documental no aporta geometría de expediente verificada.",
        }
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": PXOM, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._planning(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._planning(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "skipped", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
