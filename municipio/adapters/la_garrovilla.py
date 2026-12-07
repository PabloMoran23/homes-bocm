"""Official notice sources for La Garrovilla (Gestiona and municipal archive)."""
from __future__ import annotations

import hashlib
import html
import re
import unicodedata
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://lagarrovilla.sedelectronica.es/board/"
ARCHIVE_URL = "https://ayto-lagarrovilla.es/category/anuncios/"
USER_AGENT = "homes-municipio-la-garrovilla/1.0"
MAX_ARCHIVE_PAGES = 100
MAX_RESPONSE_BYTES = 5_000_000
_MONTHS = {
    name: number for number, names in enumerate((
        ("enero",), ("febrero",), ("marzo",), ("abril",), ("mayo",), ("junio",),
        ("julio",), ("agosto",), ("septiembre", "setiembre"), ("octubre",),
        ("noviembre",), ("diciembre",),
    ), 1) for name in names
}
_ARTICLE = re.compile(r"<article\b[^>]*>.*?</article\s*>", re.I | re.S)
_POST_ID = re.compile(r"\bpost-(\d+)\b")
_DATE = re.compile(r"(\d{1,2})\s+([a-záéíóú]+),?\s+(\d{4})", re.I)


def _plain(value: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", value)).split())


def _iso_date(value: str) -> str | None:
    match = _DATE.search(value.lower())
    if not match or match.group(2) not in _MONTHS:
        return None
    try:
        return date(int(match.group(3)), _MONTHS[match.group(2)], int(match.group(1))).isoformat()
    except ValueError:
        return None


def _absolute(url: str, base: str) -> str:
    result = urljoin(base, html.unescape(url).strip())
    parsed = urlparse(result)
    if parsed.scheme == "http" and parsed.hostname == "ayto-lagarrovilla.es":
        result = "https://" + parsed.netloc + parsed.path + (("?" + parsed.query) if parsed.query else "") + (("#" + parsed.fragment) if parsed.fragment else "")
    return result


class _ArticleParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title: list[str] = []
        self.content: list[str] = []
        self.date_text: list[str] = []
        self.categories: list[str] = []
        self.attachments: list[str] = []
        self.title_depth = 0
        self.content_depth = 0
        self.date_depth = 0
        self.category_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = set((attrs_dict.get("class") or "").split())
        if tag == "a":
            href = attrs_dict.get("href") or ""
            if href and ("wp-block-file__button" in classes or href.lower().split("?", 1)[0].endswith((".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx"))):
                self.attachments.append(href)
            if "post__title-link" in classes:
                self.title_depth = 1
            if "post__term-link" in classes:
                self.category_depth = 1
        if self.content_depth and tag == "div":
            self.content_depth += 1
        if "post__content" in classes:
            self.content_depth = 1
        if "post__meta-date" in classes:
            self.date_depth = 1

    def handle_endtag(self, tag: str) -> None:
        # Source markup closes each of these semantic elements explicitly.
        if tag == "a":
            self.title_depth = 0
            self.category_depth = 0
        if tag == "div" and self.content_depth:
            self.content_depth -= 1
        if tag == "span" and self.date_depth:
            self.date_depth = 0

    def handle_data(self, data: str) -> None:
        if self.title_depth:
            self.title.append(data)
        if self.content_depth:
            self.content.append(data)
        if self.date_depth:
            self.date_text.append(data)
        if self.category_depth:
            self.categories.append(data)


def parse_archive_page(page: str, page_url: str = ARCHIVE_URL) -> tuple[list[dict[str, Any]], str | None]:
    """Parse all municipal announcement cards and the next archive page."""
    rows: list[dict[str, Any]] = []
    for markup in _ARTICLE.findall(page):
        parser = _ArticleParser()
        parser.feed(markup)
        title = " ".join("".join(parser.title).split())
        permalink_tag = re.search(r'<a\b[^>]*class="[^"]*post__title-link[^"]*"[^>]*>', markup, re.I)
        if not permalink_tag:
            permalink_tag = re.search(r'<a\b[^>]*href="[^"]+"[^>]*class="[^"]*post__title-link[^"]*"[^>]*>', markup, re.I)
        permalink_match = re.search(r'\bhref="([^"]+)"', permalink_tag.group(0), re.I) if permalink_tag else None
        if not title or not permalink_match:
            continue
        post_match = _POST_ID.search(markup)
        permalink = _absolute(permalink_match.group(1), page_url)
        source_id = post_match.group(1) if post_match else hashlib.sha256(permalink.encode()).hexdigest()[:20]
        attachments = list(dict.fromkeys(_absolute(url, page_url) for url in parser.attachments))
        category_links = re.findall(r'<a\b[^>]*class="[^"]*post__term-link[^"]*"[^>]*>(.*?)</a>', markup, re.I | re.S)
        categories = list(dict.fromkeys(_plain(item) for item in category_links if _plain(item)))
        date_text = " ".join("".join(parser.date_text).split())
        excerpt = _plain("".join(parser.content))
        rows.append({
            "id": f"lagarrovilla-wp-{source_id}",
            "fuente": "ayuntamiento_archivo_anuncios",
            "fuente_origen": "archivo_anuncios_ayuntamiento",
            "sede": "ayto-lagarrovilla.es",
            "documento_id": source_id,
            "url": permalink,
            "titulo": title,
            "fecha_publicacion": _iso_date(date_text),
            "categoria": ", ".join(categories) if categories else None,
            "descripcion": excerpt or None,
            "adjuntos": attachments,
            "fuente_lista": page_url,
        })
    next_match = re.search(r'<a\b(?=[^>]*\b(?:rel="next"|class="[^"]*\bnext\b[^"]*"))(?=[^>]*\bhref="([^"]+)")[^>]*>', page, re.I)
    next_url = _absolute(next_match.group(1), page_url) if next_match else None
    return rows, next_url


def _fetch_page(url: str) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:
        raw = response.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            raise ValueError(f"archive page exceeds {MAX_RESPONSE_BYTES} bytes: {url}")
        return raw.decode(response.headers.get_content_charset() or "utf-8", "replace")


def _dedupe_key(row: dict[str, Any]) -> str:
    if row.get("adjuntos"):
        return "attachment:" + "|".join(sorted(row["adjuntos"]))
    title = unicodedata.normalize("NFKC", str(row.get("titulo") or "")).casefold()
    title = " ".join(title.split())
    return "title:" + title


class LaGarrovillaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://ayto-lagarrovilla.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union of the complete Gestiona board and the municipal WP archive."""
        board = read_board(board_url)
        rows = list(board.anuncios)
        by_key = {_dedupe_key(row): index for index, row in enumerate(rows)}
        truncated = board.truncated
        url: str | None = ARCHIVE_URL
        visited: set[str] = set()
        pages = 0
        while url:
            if url in visited:
                truncated = True
                break
            if pages >= MAX_ARCHIVE_PAGES:
                truncated = True
                break
            visited.add(url)
            try:
                page = _fetch_page(url)
            except (OSError, URLError, ValueError):
                truncated = True
                break
            page_rows, next_url = parse_archive_page(page, url)
            # Empty pages are valid only when explicitly represented as a WordPress archive.
            if not page_rows and "category-anuncios" not in page and "category/anuncios" not in page:
                truncated = True
                break
            for row in page_rows:
                key = _dedupe_key(row)
                if key in by_key:
                    idx = by_key[key]
                    old = rows[idx]
                    if len(str(row.get("descripcion") or "")) + len(row.get("adjuntos") or []) > len(str(old.get("descripcion") or "")) + len(old.get("adjuntos") or []):
                        rows[idx] = row
                else:
                    by_key[key] = len(rows)
                    rows.append(row)
            pages += 1
            url = next_url
        return BoardResult(board_url=board_url, anuncios=rows, clicks=board.clicks + pages, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No separate authoritative planning project feed verified; urbanism publications remain captured in anuncios."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
