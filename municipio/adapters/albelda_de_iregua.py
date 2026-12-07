"""Albelda de Iregua official notice board and municipal notice archive."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_BASE = "https://www.albelda.org"
BANDOS_URL = MUNICIPAL_BASE + "/index.php/ayuntamiento/bandos"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DATE_TEXT = re.compile(r"(\d{1,2})\s+([A-Za-zÁÉÍÓÚáéíóú]+)\s+(\d{4})")
MAX_ARCHIVE_PAGES = 500


@dataclass
class _Post:
    url: str
    title: str = ""
    published: str | None = None
    text: list[str] = field(default_factory=list)
    links: list[tuple[str, str]] = field(default_factory=list)


class _BandosParser(HTMLParser):
    """Extract Joomla blog cards or the single full article from a page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.posts: list[_Post] = []
        self.current: _Post | None = None
        self.article_depth = 0
        self.anchor: dict[str, str] | None = None
        self.time_value: str | None = None
        self.pagination: list[str] = []
        self._in_pagination = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "article":
            self.article_depth += 1
            if self.article_depth == 1:
                self.current = _Post(url="")
        if tag == "time" and self.current is not None:
            self.time_value = a.get("datetime") or None
        if tag == "a":
            href = a.get("href") or ""
            if self.article_depth and self.current is not None:
                self.anchor = {"href": href, "text": ""}
            else:
                self.anchor = {"href": href, "text": ""}
        if tag == "ul" and "pagination" in (a.get("class") or ""):
            self._in_pagination = True

    def handle_data(self, data: str) -> None:
        text = " ".join(data.split())
        if not text:
            return
        if self.article_depth and self.current is not None:
            self.current.text.append(text)
            if self.anchor is not None:
                self.anchor["text"] += (" " if self.anchor["text"] else "") + text
        if self._in_pagination and self.anchor is not None:
            self._add_page(self.anchor["href"])

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.anchor is not None:
            if self.article_depth and self.current is not None:
                href = self.anchor["href"]
                label = " ".join(self.anchor["text"].split())
                if href.startswith("/index.php/ayuntamiento/bandos/") and not self.current.url:
                    self.current.url = urljoin(MUNICIPAL_BASE, href)
                    self.current.title = label
                if href:
                    self.current.links.append((href, label))
            self.anchor = None
        if tag == "time" and self.current is not None:
            self.current.published = _published(self.time_value)
            self.time_value = None
        if tag == "article" and self.article_depth:
            self.article_depth -= 1
            if self.article_depth == 0 and self.current is not None:
                if self.current.url:
                    self.posts.append(self.current)
                self.current = None
        if tag == "ul":
            self._in_pagination = False

    def _add_page(self, href: str) -> None:
        if href and ("start=" in href or "bandos" in href):
            self.pagination.append(href)


def _published(raw: str | None) -> str | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        pass
    match = _DATE_TEXT.search(raw)
    if not match:
        return None
    month = MONTHS.get(match.group(2).lower())
    if not month:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_bandos_page(body: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse all notice cards and pagination links from one official list page."""
    parser = _BandosParser()
    parser.feed(body)
    rows: dict[str, dict[str, Any]] = {}
    for post in parser.posts:
        if not post.title:
            post.title = post.text[0] if post.text else post.url.rsplit("/", 1)[-1]
        row_id = "albelda-bando-" + hashlib.sha256(post.url.encode()).hexdigest()[:20]
        rows[row_id] = {
            "id": row_id,
            "fuente": "web_municipal_bandos",
            "url": post.url,
            "fuente_url": page_url,
            "titulo": post.title,
            "categoria": "Bandos y Noticias",
            "fecha_publicacion": post.published,
            "descripcion": " ".join(post.text).strip() or None,
            "adjuntos": [
                {"url": urljoin(MUNICIPAL_BASE, href), "titulo": label or None}
                for href, label in post.links
                if href and urljoin(MUNICIPAL_BASE, href) != post.url
            ],
        }
    pages = [urljoin(page_url, href) for href in parser.pagination]
    return list(rows.values()), pages


def _get_text(url: str, user_agent: str) -> str:
    request = Request(url, headers={"User-Agent": user_agent})
    with urlopen(request, timeout=35) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status} for {url}")
        return response.read(4_000_001).decode(response.headers.get_content_charset() or "utf-8", "replace")


def _page_key(url: str) -> str:
    parsed = urlparse(url)
    query = parse_qs(parsed.query)
    start = (query.get("start") or ["0"])[0]
    return f"{parsed.path}?start={start}"


class AlbeldaDeIreguaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://albeldadeiregua.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the full Gestiona board with every page in the municipal bandos archive."""
        user_agent = str(self.config.get("user_agent") or "homes-municipio-albelda-de-iregua/1.0")
        board = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        by_id = {row["id"]: {**row, "origen_captura": "sede_gestiona"} for row in board.anuncios}
        pending = [BANDOS_URL]
        seen_pages: set[str] = set()
        truncated = board.truncated
        archive_pages = 0
        while pending:
            url = pending.pop(0)
            key = _page_key(url)
            if key in seen_pages:
                truncated = True
                continue
            if archive_pages >= MAX_ARCHIVE_PAGES:
                truncated = True
                break
            seen_pages.add(key)
            archive_pages += 1
            try:
                body = _get_text(url, user_agent)
            except Exception:
                truncated = True
                continue
            rows, next_pages = parse_bandos_page(body, url)
            for row in rows:
                row["origen_captura"] = "web_municipal_bandos"
                by_id.setdefault(row["id"], row)
            for next_url in next_pages:
                if _page_key(next_url) not in seen_pages and all(_page_key(p) != _page_key(next_url) for p in pending):
                    pending.append(next_url)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=board.clicks + max(archive_pages - 1, 0),
            truncated=truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified official planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
