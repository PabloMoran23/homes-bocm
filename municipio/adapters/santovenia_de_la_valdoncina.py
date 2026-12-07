"""Official announcement sources for Santovenia de la Valdoncina.

The current electronic notice board is read by the shared Gestiona reader. The
municipal website also exposes a separate, paginated archive of historical
"Bandos y Anuncios"; both inventories are returned as one snapshot.
"""
from __future__ import annotations

import hashlib
import html
import re
import time
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.error import URLError
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SEDE_BOARD = "https://aytosantoveniadelavaldoncina.sedelectronica.es/board/"
ARCHIVE = "https://www.aytosantoveniadelavaldoncina.es/ayuntamiento/tablon-de-anuncios/indexOld.html"
EMPLOYMENT = "https://www.aytosantoveniadelavaldoncina.es/ayuntamiento/empleo/index.html"
ARCHIVE_HOST = "www.aytosantoveniadelavaldoncina.es"
USER_AGENT = "homes-municipio-santovenia-anuncios/1.0"
MAX_ARCHIVE_PAGES = 100
MONTHS = {m.lower(): i for i, m in enumerate(
    ("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec").split(), 1
)}

_LISTING_BLOCK = re.compile(
    r'<div\s+class="(?:par|impar)"[^>]*>(.*?)</div>\s*<hr\b', re.I | re.S
)
_TITLE_LINK = re.compile(r'<h3\b[^>]*>\s*<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.I | re.S)
_DATE = re.compile(r"(?:Fecha de publicación:\s*)?(?:\w{3}\s+)?(\w{3})\s+(\d{1,2})\s+\d\d:\d\d:\d\d(?:\s+\w+)?\s+(\d{4})", re.I)
_ISO_DATE = re.compile(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b")
_TAGS = re.compile(r"<[^>]+>")
_ATTACHMENT = re.compile(r"\.(?:pdf|docx?|xlsx?|odt|ods|zip)(?:$|\?)", re.I)


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(_TAGS.sub(" ", fragment))).strip()


def _iso_date(fragment: str) -> str | None:
    text = _text(fragment)
    m = _DATE.search(text)
    if m:
        try:
            return date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2))).isoformat()
        except (KeyError, ValueError):
            return None
    m = _ISO_DATE.search(text)
    if m:
        day, month, year = (int(x) for x in m.groups())
        try:
            return date(year, month, day).isoformat()
        except ValueError:
            return None
    return None


def parse_archive_page(page_html: str, page_url: str) -> tuple[list[dict[str, Any]], list[int]]:
    """Parse notices and explicitly linked archive page numbers."""
    notices: list[dict[str, Any]] = []
    for block in _LISTING_BLOCK.findall(page_html):
        link = _TITLE_LINK.search(block)
        if not link:
            continue
        title = _text(link.group(2))
        url = urljoin(page_url, html.unescape(link.group(1)))
        if urlparse(url).hostname != ARCHIVE_HOST or "/_contenidos/tablon-de-anuncios/" not in urlparse(url).path:
            continue
        notices.append({
            "id": "santovenia-archive-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:24],
            "origen_fuente": "archivo_municipal",
            "url": url,
            "url_listado": page_url,
            "titulo": title,
            "fecha_publicacion": _iso_date(block),
        })
    pages: set[int] = set()
    for href in re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>', page_html, re.I):
        absolute = urljoin(page_url, html.unescape(href))
        if urlparse(absolute).hostname != urlparse(ARCHIVE).hostname:
            continue
        for value in parse_qs(urlparse(absolute).query).get("page", []):
            if value.isdigit() and int(value) > 1:
                pages.add(int(value))
    return notices, sorted(pages)


class _LinksAndText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._anchor: list[str] = []
        self.text: list[str] = []
        self._content_depth = 0
        self._ignored_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "div":
            if self._content_depth:
                self._content_depth += 1
            elif (attrs_dict.get("id") or "").startswith("contenido-"):
                self._content_depth = 1
        if self._content_depth and tag in {"script", "style"}:
            self._ignored_depth += 1
        if self._content_depth and not self._ignored_depth and tag in {"br", "p", "li", "h1", "h2", "h3"}:
            self.text.append(" ")
        if self._content_depth and not self._ignored_depth and tag == "a":
            self._href = attrs_dict.get("href")
            self._anchor = []

    def handle_data(self, data: str) -> None:
        if self._content_depth and not self._ignored_depth:
            self.text.append(data)
        if self._content_depth and not self._ignored_depth and self._href is not None:
            self._anchor.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None and not self._ignored_depth:
            self.links.append((self._href, " ".join("".join(self._anchor).split())))
            self._href = None
            self._anchor = []
        if tag in {"script", "style"} and self._ignored_depth:
            self._ignored_depth -= 1
        if tag == "div" and self._content_depth:
            self._content_depth -= 1


def parse_archive_detail(page_html: str, notice: dict[str, Any]) -> dict[str, Any]:
    parsed = _LinksAndText()
    parsed.feed(page_html)
    clean_text = " ".join("".join(parsed.text).split())
    documents: dict[str, dict[str, str]] = {}
    for href, label in parsed.links:
        target = urljoin(notice["url"], html.unescape(href))
        if _ATTACHMENT.search(urlparse(target).path) or "document" in urlparse(target).path.lower() and "download" in urlparse(target).path.lower():
            documents.setdefault(target, {"titulo": label or target.rsplit("/", 1)[-1], "url": target})
    row = dict(notice)
    row["descripcion"] = clean_text[:12000] or None
    if documents:
        row["documentos"] = list(documents.values())
    detail_date = _iso_date(clean_text)
    if not row.get("fecha_publicacion") and detail_date:
        row["fecha_publicacion"] = detail_date
    return row


def parse_employment_index(page_html: str) -> list[dict[str, Any]]:
    """Return the entries in the municipal site's dedicated employment list."""
    parsed = _LinksAndText()
    parsed.feed(page_html)
    if "ofertas de empleo" not in " ".join(parsed.text).lower():
        raise ValueError("municipal employment page no longer exposes its reviewed list")
    rows = []
    for href, label in parsed.links:
        if not label.strip():
            continue
        url = urljoin(EMPLOYMENT, html.unescape(href))
        path = urlparse(url).path
        if (urlparse(url).hostname != ARCHIVE_HOST or not path.startswith("/ayuntamiento/empleo/")
                or path.endswith("/index.html")):
            continue
        rows.append({
            "id": "santovenia-empleo-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:24],
            "origen_fuente": "empleo_municipal",
            "url": url,
            "url_listado": EMPLOYMENT,
            "titulo": label,
            "fecha_publicacion": None,
        })
    return rows


def read_archive(
    *, fetch: Callable[[str], str] | None = None, delay_s: float = 0.1,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Read every page linked by the official archive; any gap marks truncation."""
    if fetch is None:
        def fetch(url: str) -> str:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=30) as response:
                body = response.read(2_000_001)
                if len(body) > 2_000_000:
                    raise ValueError(f"archive page exceeds response limit: {url}")
                return body.decode(response.headers.get_content_charset() or "utf-8", "replace")

    queue = [ARCHIVE]
    visited: set[str] = set()
    rows: dict[str, dict[str, Any]] = {}
    truncated = False
    while queue:
        url = queue.pop(0)
        if url in visited:
            continue
        if len(visited) >= max_pages:
            truncated = True
            break
        if visited:
            time.sleep(delay_s)
        visited.add(url)
        try:
            content = fetch(url)
            page_rows, linked_pages = parse_archive_page(content, url)
        except (OSError, URLError, ValueError, TimeoutError):
            truncated = True
            continue
        for row in page_rows:
            rows.setdefault(row["id"], row)
        for number in linked_pages:
            target = f"{ARCHIVE}?page={number}"
            if target not in visited and target not in queue:
                queue.append(target)
    return BoardResult(ARCHIVE, list(rows.values()), max(0, len(visited) - 1), truncated)


class SantoveniaDeLaValdoncinaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.aytosantoveniadelavaldoncina.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        current = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        archive = read_archive(delay_s=float(self.config.get("request_delay_s") or 0.1))
        employment_rows: list[dict[str, Any]] = []
        employment_truncated = False
        try:
            req = Request(EMPLOYMENT, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=30) as response:
                body = response.read(2_000_001)
                if len(body) > 2_000_000:
                    raise ValueError("municipal employment list exceeds response limit")
                employment_html = body.decode(response.headers.get_content_charset() or "utf-8", "replace")
            employment_rows = parse_employment_index(employment_html)
        except (OSError, URLError, ValueError, TimeoutError):
            employment_truncated = True
        merged: dict[str, dict[str, Any]] = {}
        for row in current.anuncios:
            merged[row["id"]] = {**row, "origen_fuente": "gestiona"}
        for row in archive.anuncios:
            # Expand each archived notice for source descriptions and attachments.
            try:
                time.sleep(float(self.config.get("request_delay_s") or 0.1))
                req = Request(row["url"], headers={"User-Agent": USER_AGENT})
                with urlopen(req, timeout=30) as response:
                    body = response.read(2_000_001)
                    if len(body) > 2_000_000:
                        raise ValueError("archive notice detail exceeds response limit")
                    detail = body.decode(response.headers.get_content_charset() or "utf-8", "replace")
                enriched = parse_archive_detail(detail, row)
            except (OSError, URLError, ValueError, TimeoutError):
                archive.truncated = True
                enriched = row
            merged.setdefault(enriched["id"], enriched)
        for row in employment_rows:
            try:
                time.sleep(float(self.config.get("request_delay_s") or 0.1))
                req = Request(row["url"], headers={"User-Agent": USER_AGENT})
                with urlopen(req, timeout=30) as response:
                    body = response.read(2_000_001)
                    if len(body) > 2_000_000:
                        raise ValueError("municipal employment notice exceeds response limit")
                    detail = body.decode(response.headers.get_content_charset() or "utf-8", "replace")
                enriched = parse_archive_detail(detail, row)
            except (OSError, URLError, ValueError, TimeoutError):
                employment_truncated = True
                enriched = row
            merged.setdefault(enriched["id"], enriched)
        return BoardResult(
            board_url=board_url,
            anuncios=list(merged.values()),
            clicks=current.clicks + archive.clicks,
            truncated=current.truncated or archive.truncated or employment_truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence feed"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable current planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
