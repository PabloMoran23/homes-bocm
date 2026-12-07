"""Capture Oímbra's active e-board and the municipal bandos archive."""
from __future__ import annotations

import hashlib
import html
import re
import urllib.request
from datetime import date
from html.parser import HTMLParser
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://www.oimbra.gal/taboleiros-e-bandos-municipais/bandos/"
SUBSIDIES_URL = "https://www.oimbra.gal/programa-municipal-subvencions/"
ARCHIVE_HOST = "www.oimbra.gal"
MAX_ARCHIVE_PAGES = 100


def _iso_date(text: str) -> str | None:
    match = re.search(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)", text)
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


class _ArchiveParser(HTMLParser):
    """Extract every post card and its published link/date from archive HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.posts: list[dict[str, Any]] = []
        self.current: dict[str, Any] | None = None
        self.stack: list[str] = []
        self.capture_title = False
        self.title_parts: list[str] = []
        self.capture_text = False
        self.text_parts: list[str] = []
        self.next_url: str | None = None
        self._tag_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {k: v or "" for k, v in attrs}
        classes = attrs_dict.get("class", "").split()
        if tag == "article" and "post" in classes:
            self.current = {"class": attrs_dict.get("class", ""), "links": []}
            self.text_parts = []
            self._tag_depth = 1
        elif self.current is not None:
            self._tag_depth += 1
            if tag in ("h1", "h2", "h3"):
                self.capture_title = True
                self.title_parts = []
            if tag == "a" and attrs_dict.get("href"):
                self.current["links"].append((attrs_dict["href"], attrs_dict.get("class", "")))
        if tag == "a" and (attrs_dict.get("rel", "") == "next" or "next" in classes):
            self.next_url = attrs_dict.get("href") or self.next_url

    def handle_data(self, data: str) -> None:
        if self.current is not None:
            self.text_parts.append(data)
            if self.capture_title:
                self.title_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.current is None:
            return
        if tag in ("h1", "h2", "h3") and self.capture_title:
            self.current["title"] = " ".join("".join(self.title_parts).split())
            self.capture_title = False
        if tag == "article":
            classes = self.current["class"].split()
            key = next((x[5:] for x in classes if x.startswith("post-") and x[5:].isdigit()), None)
            links = self.current["links"]
            permalink = next((h for h, c in links if "post-link" in c), None)
            if not permalink:
                permalink = next((h for h, _ in links if urlparse(h).hostname == ARCHIVE_HOST and "/wp-content/" not in h and h.rstrip("/") != ARCHIVE_URL.rstrip("/")), None)
            title = self.current.get("title", "").strip()
            if title and permalink:
                self.current.update({"key": key, "permalink": permalink, "body_text": " ".join("".join(self.text_parts).split())})
                self.posts.append(self.current)
            self.current = None
            self.capture_title = False
            self.text_parts = []
            self._tag_depth = 0
        else:
            self._tag_depth = max(0, self._tag_depth - 1)


def parse_archive_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    parser = _ArchiveParser()
    parser.feed(page)
    parser.close()
    records: list[dict[str, Any]] = []
    for post in parser.posts:
        source_url = urljoin(page_url, html.unescape(post["permalink"]))
        if urlparse(source_url).hostname != ARCHIVE_HOST:
            continue
        key = post.get("key") or hashlib.sha256(source_url.encode()).hexdigest()[:20]
        date_text = _iso_date(post.get("body_text", ""))
        category = next((c.removeprefix("category-") for c in post["class"].split()
                         if c.startswith("category-") and not c.removeprefix("category-").isdigit()), None)
        links = []
        for href, _ in post["links"]:
            absolute = urljoin(page_url, html.unescape(href))
            if absolute != source_url and urlparse(absolute).hostname == ARCHIVE_HOST and "/wp-content/" in urlparse(absolute).path:
                links.append(absolute)
        records.append({
            "id": f"oimbra-web-bando-{key}", "fuente_detalle": "oimbra_gal_bandos",
            "url": source_url, "pagina_origen": page_url, "titulo": post["title"],
            "fecha_publicacion": date_text, "categoria": category,
            "adjuntos": list(dict.fromkeys(links)),
        })
    next_url = urljoin(page_url, html.unescape(parser.next_url)) if parser.next_url else None
    if next_url and urlparse(next_url).hostname != ARCHIVE_HOST:
        next_url = None
    return records, next_url


def _fetch_archive(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "homes-municipio-oimbra/1.0"})
    with urllib.request.urlopen(request, timeout=40) as response:
        payload = response.read(4_000_001)
        if len(payload) > 4_000_000:
            raise ValueError(f"Oímbra archive page exceeds 4 MB: {url}")
        return payload.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def read_archive(start_url: str = ARCHIVE_URL, *, fetch: Callable[[str], str] = _fetch_archive,
                 max_pages: int = MAX_ARCHIVE_PAGES) -> tuple[list[dict[str, Any]], int, bool]:
    """Read the complete archive, retaining rows and flagging failed/looping pages."""
    rows: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    current: str | None = start_url
    pages = 0
    truncated = False
    while current and pages < max_pages:
        if current in seen:
            truncated = True
            break
        seen.add(current)
        try:
            page = fetch(current)
        except Exception:
            truncated = True
            break
        posts, next_url = parse_archive_page(page, current)
        if not posts and pages == 0:
            # A changed or unexpectedly empty first page must not be called complete.
            truncated = True
            break
        for row in posts:
            rows.setdefault(row["id"], row)
        pages += 1
        current = next_url
    if current:
        truncated = True
    return list(rows.values()), pages, truncated


class _PdfLinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.href: str | None = None
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.parts = []

    def handle_data(self, data: str) -> None:
        if self.href:
            self.parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href:
            self.links.append((self.href, " ".join("".join(self.parts).split())))
            self.href = None


def parse_subsidies_page(page: str, page_url: str = SUBSIDIES_URL) -> list[dict[str, Any]]:
    parser = _PdfLinkParser()
    parser.feed(page)
    parser.close()
    rows = []
    for href, label in parser.links:
        url = urljoin(page_url, html.unescape(href))
        if urlparse(url).hostname != ARCHIVE_HOST or not urlparse(url).path.lower().endswith(".pdf"):
            continue
        label = label.strip()
        if not label:
            continue
        digest = hashlib.sha256(url.encode()).hexdigest()[:20]
        rows.append({
            "id": f"oimbra-subvencion-{digest}", "fuente_detalle": "oimbra_gal_programa_subvencions",
            "url": url, "pagina_origen": page_url,
            "titulo": f"Convocatoria municipal de subvención: {label}",
            "descripcion": f"Convocatoria publicada en el Programa Municipal de Subvencións; categoría original: {label}.",
            "categoria": "Programa municipal de subvencións", "procedimiento": label,
            "fecha_publicacion": None, "adjuntos": [url],
        })
    return rows


class OimbraAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.oimbra.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Official e-board uses a self-signed certificate. The municipal website
        # links to this host, and the shared reader retains its Wicket pagination.
        board = read_board(board_url, insecure_ssl=True,
                           delay_s=float(self.config.get("request_delay_s", 0.1)))
        archive_rows, pages, archive_truncated = read_archive()
        subsidies_truncated = False
        try:
            subsidy_rows = parse_subsidies_page(_fetch_archive(SUBSIDIES_URL))
            if not subsidy_rows:
                subsidies_truncated = True
        except Exception:
            subsidy_rows = []
            subsidies_truncated = True
        combined: dict[str, dict[str, Any]] = {
            row["id"]: {**row, "fuente_detalle": "oimbra_sedelectronica_gal"}
            for row in board.anuncios
        }
        for row in archive_rows:
            combined.setdefault(row["id"], row)
        for row in subsidy_rows:
            combined.setdefault(row["id"], row)
        return BoardResult(board_url=board_url, anuncios=list(combined.values()),
                           clicks=board.clicks + max(0, pages - 1),
                           truncated=board.truncated or archive_truncated or subsidies_truncated)

    @staticmethod
    def _disabled(out_jsonl: Any) -> dict[str, Any]:
        from pathlib import Path
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un inventario municipal consultable de expedientes de planeamiento; la página SIOTUGA oficial no devuelve registros del municipio sin una sesión/formulario interactivo."}

    def backfill_proyectos(self, out_jsonl: Any) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_proyectos(self, out_jsonl: Any, state_path: Any) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def backfill_licencias(self, out_jsonl: Any) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_licencias(self, out_jsonl: Any, state_path: Any) -> dict[str, Any]:
        return self._disabled(out_jsonl)
