"""Velilla del Río Carrión municipal notice boards and planning archive."""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urljoin, urlparse
from urllib.request import HTTPCookieProcessor, Request, build_opener
import http.cookiejar

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

URBANISMO = "https://velilladelriocarrion.es/ayuntamiento/urbanismo/"
URBANISMO_LISTS = (
    URBANISMO + "?g=10&st=0",  # Documentación informativa
    URBANISMO + "?g=10&st=1",  # En tramitación / información pública
    URBANISMO + "?g=10&st=2",  # Cerrado (archivo)
    URBANISMO + "?g=20",       # Licencias y otros actos de intervención
)
PLANNING = "https://servicios.jcyl.es/PlanPublica/lplanes.plau?municipio=3419910006901%20"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_DOC_ID = re.compile(r"(?:doGoBoletin|doOpen)\(\s*'?(\d+)")
_NEXT = re.compile(r"unescape\(['\"]([^'\"]+)['\"]\)")
_OFFSET = re.compile(r"(?:^|&)pager\.offset=(\d+)")


def _iso_dmy(value: str) -> str | None:
    match = _DMY.match(value.strip())
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


class _ArticleParser(HTMLParser):
    """Extract public entries from the municipal WordPress list cards."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.articles: list[dict[str, Any]] = []
        self.article: dict[str, Any] | None = None
        self.capture: str | None = None
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        classes = set((attrs.get("class") or "").split())
        if tag == "article":
            self.article = {"links": []}
        elif self.article is not None and tag == "a" and attrs.get("href"):
            self.article["links"].append((attrs["href"], ""))
        elif self.article is not None and tag == "time":
            self.article["date"] = attrs.get("datetime")
        if self.article is not None and tag == "h1":
            self.capture, self.parts = "categoria", []
        elif self.article is not None and tag in ("h2", "h3", "h4"):
            self.capture, self.parts = "title", []
        elif self.article is not None and ("entry-content" in classes or "post-content" in classes):
            self.capture, self.parts = "description", []

    def handle_data(self, data: str) -> None:
        if self.capture:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.article is not None and self.capture and tag in ("h1", "h2", "h3", "h4", "div"):
            value = " ".join("".join(self.parts).split())
            if value:
                self.article[self.capture] = value
            self.capture = None
        if tag == "article" and self.article is not None:
            self.articles.append(self.article)
            self.article = None


def parse_municipal_list(page: str, source_url: str) -> list[dict[str, Any]]:
    parser = _ArticleParser()
    parser.feed(page)
    out = []
    for article in parser.articles:
        title = article.get("title")
        if not title:
            continue
        href = next((h for h, _ in article["links"] if h), source_url)
        url = urljoin(source_url, href)
        published = article.get("date")
        published = published[:10] if isinstance(published, str) and re.match(r"^\d{4}-\d\d-\d\d", published) else None
        identity = urlparse(url)._replace(query="", fragment="").geturl() or title
        out.append({
            "id": "velilla-web-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "fuente": "web_municipal_urbanismo", "url": url, "titulo": title,
            "fecha_publicacion": published,
            "categoria": article.get("categoria"),
            "descripcion": article.get("description"),
        })
    return out


class _PlanningPageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self.row: list[str] | None = None
        self.cell: list[str] | None = None
        self.next_query: str | None = None
        self.doc_ids: list[str | None] = []
        self.current_id: str | None = None
        self.in_results = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        if tag == "tr":
            self.row = []
            self.current_id = None
        elif tag == "td" and self.row is not None:
            self.cell = []
        elif tag == "a":
            onclick = attrs.get("onclick", "")
            if "pager.offset=" in onclick:
                found = _NEXT.search(onclick)
                if found:
                    self.next_query = unquote(found.group(1))
            doc = _DOC_ID.search(onclick)
            if doc:
                self.current_id = doc.group(1)

    def handle_data(self, data: str) -> None:
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self.row is not None and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if len(self.row) >= 5 and self.row[4]:
                self.rows.append(self.row)
                self.doc_ids.append(self.current_id)
            self.row = None


class _LinksParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[dict[str, str]] = []
        self.link: dict[str, str] | None = None
        self.title: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            self.link = {"url": attrs["href"], "title": attrs.get("title", ""), "text": ""}
        elif tag == "time" and attrs.get("datetime"):
            self.title = attrs["datetime"]

    def handle_data(self, data: str) -> None:
        if self.link is not None:
            self.link["text"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.link is not None:
            self.link["text"] = " ".join(self.link["text"].split())
            self.links.append(self.link)
            self.link = None


def parse_planning_page(page: str, source_url: str = PLANNING) -> tuple[list[dict[str, Any]], str | None]:
    parsed = _PlanningPageParser()
    parsed.feed(page)
    records = []
    for cells, doc_id in zip(parsed.rows, parsed.doc_ids):
        published = _iso_dmy(cells[2])
        agreement = _iso_dmy(cells[3])
        title = cells[4]
        if not doc_id or not title:
            continue
        doc_url = urljoin(source_url, f"/PlanPublica/ldoc_files.do?cDocId={doc_id}")
        records.append({
            "id": f"velilla-plau-{doc_id}", "municipio": "Velilla del Río Carrión",
            "codigo_ine": "34199", "titulo": title,
            "tipo": f"{cells[0]} {cells[1]}".strip(),
            "fecha_publicacion": published,
            "fecha_acuerdo": agreement, "url": source_url, "url_documento": doc_url,
            "source": "ayuntamiento", "origen": "PLAU Castilla y León",
            "descripcion": title, "publication_ready": False,
            "geometry_status": "El archivo PLAU no vincula geometría al registro",
            "geometry": None, "lat": None, "lon": None,
        })
    return records, parsed.next_query


class VelillaDelRioCarrionAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://velilladelriocarrion.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona carries the current official notices. The municipality's own
        # urbanism section exposes separate current, closed and land-use lists.
        main = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.1)))
        rows = {r["id"]: r for r in main.anuncios}
        truncated = main.truncated
        pages = 0
        opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
        for source in URBANISMO_LISTS:
            try:
                req = Request(source, headers={"User-Agent": self.config.get("user_agent", "homes-municipio/1.0")})
                with opener.open(req, timeout=30) as response:
                    body = response.read(2_000_001)
                    if len(body) > 2_000_000:
                        raise ValueError("municipal urbanism page exceeds response bound")
                    text = body.decode(response.headers.get_content_charset() or "utf-8", "replace")
                pages += 1
                if "No hay contenido de este tipo" not in html.unescape(re.sub(r"<[^>]+>", " ", text)):
                    parsed = parse_municipal_list(text, source)
                    if not parsed:
                        truncated = True
                    for row in parsed:
                        detail_url = row["url"]
                        try:
                            detail = self._fetch_html(opener, detail_url)
                            pages += 1
                            links = self._related_documents(detail, detail_url)
                            for link in list(links):
                                if "anuncio" in link["titulo"].lower() and not link["url"].lower().endswith(".pdf"):
                                    nested = self._fetch_html(opener, link["url"])
                                    pages += 1
                                    links.extend(self._related_documents(nested, link["url"], pdf_only=True))
                            if links:
                                row["documentos"] = links
                        except Exception:
                            truncated = True
                        rows.setdefault(row["id"], row)
            except Exception:
                truncated = True
        return BoardResult(board_url, list(rows.values()), main.clicks + pages, truncated)

    def _fetch_html(self, opener: Any, url: str) -> str:
        if urlparse(url).hostname not in {"velilladelriocarrion.es", "www.velilladelriocarrion.es"}:
            raise ValueError("unexpected host in municipal urbanism link")
        req = Request(url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio/1.0")})
        with opener.open(req, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("municipal urbanism page exceeds response bound")
            return body.decode(response.headers.get_content_charset() or "utf-8", "replace")

    @staticmethod
    def _related_documents(page: str, page_url: str, pdf_only: bool = False) -> list[dict[str, str]]:
        parsed = _LinksParser()
        parsed.feed(page)
        results = []
        for link in parsed.links:
            url = urljoin(page_url, html.unescape(link["url"]))
            text = link["text"] or link["title"] or url.rsplit("/", 1)[-1]
            path = urlparse(url).path.lower()
            is_pdf = path.endswith(".pdf")
            is_download = "/download/" in path
            is_notice = "anuncio" in text.lower() and urlparse(url).hostname in {"velilladelriocarrion.es", "www.velilladelriocarrion.es"}
            if is_pdf or is_download or is_notice:
                if not pdf_only or is_pdf or is_download:
                    results.append({"titulo": text, "url": url})
        return results

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_planning(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_planning(out_jsonl)

    def _write_planning(self, out_jsonl: Path) -> dict[str, Any]:
        opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
        url = self.config.get("planning_url", PLANNING)
        visited: set[str] = set()
        offsets = {0}
        rows: dict[str, dict[str, Any]] = {}
        while url and url not in visited and len(visited) < 20:
            visited.add(url)
            req = Request(url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio/1.0")})
            with opener.open(req, timeout=35) as response:
                body = response.read(2_000_001)
                if len(body) > 2_000_000:
                    raise ValueError("PLAU page exceeds response bound")
                page = body.decode(response.headers.get_content_charset() or "iso-8859-1", "replace")
            records, next_query = parse_planning_page(page, url)
            if not records:
                raise ValueError("PLAU page contains no parsed planning rows")
            previous_count = len(rows)
            for record in records:
                rows.setdefault(record["id"], record)
            offset_match = _OFFSET.search(next_query or "")
            next_offset = int(offset_match.group(1)) if offset_match else None
            if len(rows) == previous_count or next_offset in offsets:
                url = None
            else:
                if next_offset is not None:
                    offsets.add(next_offset)
                url = urljoin("https://servicios.jcyl.es/PlanPublica/", next_query) if next_query else None
        if url and url in visited:
            raise ValueError("PLAU pagination loop")
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows.values()), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "pages": len(visited), "source": PLANNING}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}
