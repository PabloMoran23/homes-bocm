"""Public notice board and published planning documents for Vedra."""
from __future__ import annotations

import html
import hashlib
import json
import re
import http.cookiejar
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse
from urllib.request import HTTPCookieProcessor, Request, build_opener

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.vedra.es/sxc/gl/informacion/tablon/index.html"
PLAN_URL = "https://www.concellodevedra.es/gl/node/33"
DEVELOPMENT_PLAN_URL = "https://www.concellodevedra.es/es/content/planeamiento-de-desarrollo"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_EXP = re.compile(r"\bEXP(?:EDIENTE)?\s*:\s*([^\s<]+)", re.I)


def _plain(value: str) -> str:
    return " ".join(html.unescape(value).split())


def _iso(value: str) -> str | None:
    match = _DMY.match(value.strip())
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


class _ListingParser(HTMLParser):
    """Extract notice cards and pagination links without interpreting topics."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[dict[str, Any]] = []
        self.pages: list[str] = []
        self._card_depth = 0
        self._card: dict[str, Any] | None = None
        self._capture: str | None = None
        self._parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        classes = (attr.get("class") or "").split()
        if tag == "div" and "noticia" in classes:
            self._card_depth += 1
            if self._card_depth == 1:
                self._card = {"url": None, "departamento": "", "fecha_publicacion": None, "titulo": ""}
        if self._card is not None:
            if tag == "a" and attr.get("href", "").endswith(".html") and self._card["url"] is None:
                self._card["url"] = attr["href"]
                self._card["departamento"] = ""
                self._capture = "departamento"
                self._parts = []
            elif tag == "p" and "fecha" in classes:
                self._capture = "fecha"
                self._parts = []
            elif tag == "p" and not self._card["titulo"]:
                self._capture = "titulo"
                self._parts = []
        if tag == "a" and "page-link" in classes and attr.get("href"):
            self.pages.append(attr["href"])

    def handle_data(self, data: str) -> None:
        if self._capture:
            self._parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._capture == "departamento" and self._card is not None:
            self._card["departamento"] = _plain("".join(self._parts))
            self._capture = None
            self._parts = []
        if tag == "p" and self._capture and self._card is not None:
            text = _plain("".join(self._parts))
            if self._capture == "fecha":
                self._card["fecha_publicacion"] = _iso(text)
            elif text:
                self._card["titulo"] = text
            self._capture = None
            self._parts = []
        if tag == "div" and self._card_depth:
            self._card_depth -= 1
            if self._card_depth == 0 and self._card is not None:
                if self._card["url"] and self._card["titulo"]:
                    self.cards.append(self._card)
                self._card = None


class _DetailParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.article_depth = 0
        self.in_article = False
        self.in_attachment_list = False
        self.in_title = False
        self.title_parts: list[str] = []
        self.article_parts: list[str] = []
        self.attachments: list[dict[str, str]] = []
        self._attachment: dict[str, str] | None = None
        self._attachment_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        classes = (attr.get("class") or "").split()
        if tag == "p" and "top40" in classes:
            self.in_title = True
        if tag == "div" and "article" in classes:
            self.article_depth += 1
            self.in_article = True
        if self.in_article and tag == "div" and "listado-pag" in classes:
            self.in_attachment_list = True
        if self.in_attachment_list and tag == "a" and attr.get("href"):
            self._attachment = {"url": attr["href"], "nombre": "", "fallback": attr.get("title") or ""}
            self._attachment_depth = 1
        elif self._attachment is not None:
            if tag == "a":
                self._attachment_depth += 1
            elif tag in ("span", "b", "strong"):
                self._attachment_depth += 1

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.in_article:
            self.article_parts.append(data)
        if self._attachment is not None:
            self._attachment["nombre"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "p" and self.in_title:
            self.in_title = False
        if self._attachment is not None:
            if tag == "a":
                self._attachment_depth -= 1
                if self._attachment_depth <= 0:
                    self._attachment["nombre"] = _plain(self._attachment["nombre"] or self._attachment["fallback"])
                    self.attachments.append(self._attachment)
                    self._attachment = None
            elif tag in ("span", "b", "strong"):
                self._attachment_depth -= 1
        if tag == "div" and self.article_depth:
            self.article_depth -= 1
            if not self.article_depth:
                self.in_article = False
                self.in_attachment_list = False


class _FileLinkParser(HTMLParser):
    """Keep CMS file attachments and ignore unrelated footer PDF links."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.in_file = False
        self.href: str | None = None
        self.label: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        if tag == "span" and "file" in (attr.get("class") or "").split():
            self.in_file = True
        if self.in_file and tag == "a" and attr.get("href"):
            self.href = attr["href"]
            self.label = []

    def handle_data(self, data: str) -> None:
        if self.in_file and self.href:
            self.label.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.in_file and self.href:
            self.links.append((self.href, _plain("".join(self.label))))
            self.href = None
            self.label = []
        if tag == "span" and self.in_file:
            self.in_file = False


def _file_links(page: str, source_url: str) -> list[tuple[str, str]]:
    parser = _FileLinkParser()
    parser.feed(page)
    return sorted(set((urljoin(source_url, html.unescape(url)), name) for url, name in parser.links))


def parse_listing(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    parser = _ListingParser()
    parser.feed(page)
    rows = []
    for card in parser.cards:
        source_url = urljoin(page_url, card["url"])
        source_id = urlparse(source_url).path.rsplit("/", 1)[-1].removesuffix(".html")
        rows.append({
            "id": f"vedra-tablon-{source_id}",
            "fuente": "tablon_vedra",
            "source_url": source_url,
            "url": source_url,
            "titulo": card["titulo"],
            "fecha_publicacion": card["fecha_publicacion"],
            "categoria": card["departamento"] or None,
        })
    return rows, [urljoin(page_url, link) for link in parser.pages]


def parse_detail(page: str, detail_url: str) -> dict[str, Any]:
    parser = _DetailParser()
    parser.feed(page)
    text = _plain(" ".join(parser.article_parts))
    expediente = _EXP.search(text)
    attachments = []
    for attachment in parser.attachments:
        url = urljoin(detail_url, html.unescape(attachment["url"]))
        attachments.append({"nombre": attachment["nombre"], "url": url})
    return {
        "titulo": _plain(" ".join(parser.title_parts)) or None,
        "descripcion": text or None,
        "expediente": expediente.group(1).rstrip(".,;") if expediente else None,
        "adjuntos": attachments,
    }


def _fetch(request: Request, opener: Any, timeout: float = 30) -> str:
    with opener.open(request, timeout=timeout) as response:
        return response.read(4_000_001).decode(response.headers.get_content_charset() or "utf-8", "replace")


def _is_board_html(page: str) -> bool:
    return "formBuscadorNoticias" in page and "Taboleiro" in page


def _read_pages(
    first_url: str,
    first_html: str,
    fetch: Callable[[Request], str],
    *,
    listing_method: str = "GET",
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read all numbered result pages, reporting loops and failed continuation pages."""
    rows: dict[str, dict[str, Any]] = {}
    page_html = first_html
    page_url = first_url
    requested = {first_url}
    successful_pages = 1
    truncated = False
    while True:
        page_rows, links = parse_listing(page_html, page_url)
        for row in page_rows:
            rows.setdefault(row["id"], row)
        current_page = int(parse_qs(urlparse(page_url).query).get("page", ["1"])[0])
        next_url = next((url for url in links
                         if int(parse_qs(urlparse(url).query).get("page", ["1"])[0]) > current_page), None)
        if not next_url:
            # The public board explicitly states its unfiltered 100-result cap.
            if listing_method == "GET" and len(rows) >= 100 and not links:
                truncated = True
            break
        requested.add(next_url)
        try:
            page_html = fetch(Request(next_url, headers={"User-Agent": "homes-municipio-vedra/1.0"}))
        except Exception:
            truncated = True
            break
        if not _is_board_html(page_html):
            truncated = True
            break
        successful_pages += 1
        page_url = next_url
    return list(rows.values()), successful_pages, truncated


def capture_board(
    board_url: str = BOARD_URL,
    *,
    fetch: Callable[[Request], str] | None = None,
    first_archive_year: int = 1900,
    current_year: int | None = None,
    timeout: float = 30,
) -> BoardResult:
    """Union the visible paginated board and its official date-search archive."""
    opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
    if fetch is None:
        fetch = lambda request: _fetch(request, opener, timeout)
    first = fetch(Request(board_url, headers={"User-Agent": "homes-municipio-vedra/1.0"}))
    if not _is_board_html(first):
        raise ValueError(f"A resposta non é o taboleiro oficial de Vedra: {board_url}")

    all_rows: dict[str, dict[str, Any]] = {}
    visited_list_pages = 0
    truncated = False
    visible, page_count, page_gap = _read_pages(board_url, first, fetch)
    visited_list_pages += page_count
    truncated |= page_gap
    for row in visible:
        all_rows.setdefault(row["id"], row)

    end_year = current_year or date.today().year
    # The official date search accepts an open historical range and returns more
    # than the unfiltered 100-result view; paginate that search too if links appear.
    body = urlencode({
            "startDate": f"01/01/{first_archive_year}",
            "endDate": f"31/12/{end_year}",
            "search": "search",
    }).encode("ascii")
    req = Request(board_url, data=body, headers={
            "User-Agent": "homes-municipio-vedra/1.0",
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": board_url,
    })
    try:
        page = fetch(req)
        if not _is_board_html(page):
            truncated = True
        else:
            archive_rows, count, gap = _read_pages(board_url, page, fetch, listing_method="POST")
            visited_list_pages += count
            truncated |= gap or len(archive_rows) >= 1000
            for row in archive_rows:
                # Date-search rows cover the public archive; merge over duplicates
                # from the current view by the announcement's source identifier.
                all_rows[row["id"]] = {**all_rows.get(row["id"], {}), **row}
    except Exception:
        truncated = True

    # Detail pages carry the expediente, narrative and official attachment URLs.
    for row in all_rows.values():
        try:
            page = fetch(Request(row["source_url"], headers={"User-Agent": "homes-municipio-vedra/1.0"}))
            detail = parse_detail(page, row["source_url"])
            if detail["titulo"]:
                row["titulo"] = detail["titulo"]
            row.update({key: value for key, value in detail.items() if value is not None})
            row["url"] = row["source_url"]
            # Search results label the originating municipal service; no separate
            # procedure field is published on this platform's board cards.
            row.setdefault("procedimiento", None)
        except Exception:
            truncated = True

    return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=max(0, visited_list_pages - 1), truncated=truncated)


class VedraAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.concellodevedra.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return capture_board(board_url, timeout=float(self.config.get("timeout", 30)))

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # Official municipal planning pages publish the current PXOM and two
        # development-planning documents. Keep the PXOM volumes together, while
        # retaining each distinct development plan as its own published record.
        from urllib.request import urlopen

        with urlopen(Request(PLAN_URL, headers={"User-Agent": "homes-municipio-vedra/1.0"}), timeout=30) as response:
            page = response.read(2_000_001).decode(response.headers.get_content_charset() or "utf-8", "replace")
        pxom_files = _file_links(page, PLAN_URL)
        pdfs = [url for url, _ in pxom_files if "PXOM" in url.upper()]
        if not pdfs or "2007" not in html.unescape(re.sub(r"<[^>]+>", " ", page)):
            raise ValueError("Vedra official PXOM page no longer exposes its published 2007 plan volumes")
        rows = [{
            "id": "vedra-proy-pxom-2007",
            "municipio": "Vedra", "codigo_ine": "15089",
            "titulo": "Plan general de ordenación municipal de Vedra (PXOM)",
            "tipo": "PXOM", "fase": "aprobación definitiva",
            "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
            "url": PLAN_URL, "url_documento": pdfs[0], "documentos": pdfs,
            "source": "ayuntamiento", "origen": "planeamiento_municipal",
            "descripcion": "PXOM publicado por el Concello; la página oficial indica aprobación en 2007.",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "La ficha y los volúmenes del plan no aportan geometría municipal utilizable.",
        }]
        with urlopen(Request(DEVELOPMENT_PLAN_URL, headers={"User-Agent": "homes-municipio-vedra/1.0"}), timeout=30) as response:
            development_page = response.read(2_000_001).decode(response.headers.get_content_charset() or "utf-8", "replace")
        development_files = _file_links(development_page, DEVELOPMENT_PLAN_URL)
        if not development_files or "Planeamiento de Desarrollo" not in re.sub(r"<[^>]+>", " ", development_page):
            raise ValueError("Vedra development-planning page no longer exposes its official documents")
        for document_url, filename in development_files:
            title = re.sub(r"[_]+", " ", re.sub(r"\.pdf$", "", filename, flags=re.I)).strip()
            rows.append({
                "id": "vedra-proy-" + hashlib.sha256(document_url.encode()).hexdigest()[:16],
                "municipio": "Vedra", "codigo_ine": "15089",
                "titulo": title, "tipo": "planeamiento de desarrollo", "fase": None,
                "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
                "url": DEVELOPMENT_PLAN_URL, "url_documento": document_url,
                "documentos": [document_url], "source": "ayuntamiento",
                "origen": "planeamiento_municipal",
                "descripcion": "Documento publicado en el apartado municipal Planeamiento de Desarrollo.",
                "lat": None, "lon": None, "geometry": None,
                "publication_ready": False,
                "geometry_status": "El documento publicado no aporta geometría municipal utilizable en la ficha.",
            })
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": [PLAN_URL, DEVELOPMENT_PLAN_URL], "documents": len(pdfs) + len(development_files), "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
