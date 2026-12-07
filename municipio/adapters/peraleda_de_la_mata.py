"""Public notice capture for Peraleda de la Mata.

The current electronic notice board is Gestiona.  The municipal website also
publishes a legacy Tablón de Anuncios archive, which is read as a second source.
"""
from __future__ import annotations

import html
import re
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://peraledadelamata.sedelectronica.es/board/"
ARCHIVE_URL = "https://www.peraledadelamata.es/tablon-de-anuncios"
WEB_HOST = "www.peraledadelamata.es"
USER_AGENT = "homes-municipio-peraleda-de-la-mata/1.0"
MAX_ARCHIVE_PAGES = 100

MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DATE = re.compile(r"\b(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s+(?:de\s+)?(\d{4})\b", re.I)
_ASSET = re.compile(r"/content/id/(\d+)(?:[/?#]|$)")


def _clean(value: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", value)).split())


def _iso_date(value: str) -> str | None:
    match = _DATE.search(value.lower())
    if not match:
        return None
    day, month, year = int(match[1]), MONTHS.get(match[2]), int(match[3])
    if not month:
        return None
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


class _ArchiveParser(HTMLParser):
    """Extract archive cards, optional next-page links, details and files."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[dict[str, str]] = []
        self.attachments: list[dict[str, str]] = []
        self.next_links: list[str] = []
        self._card_depth = 0
        self._card_title = ""
        self._card_url = ""
        self._anchor_depth = 0
        self._anchor_text: list[str] = []
        self._anchor_href = ""
        self._anchor_classes = ""
        self._in_content = False
        self._content_depth = 0
        self._content_text: list[str] = []
        self._dates: list[str] = []
        self._date_depth = 0
        self._date_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        at = dict(attrs)
        classes = at.get("class", "") or ""
        if tag == "div":
            if self._card_depth:
                self._card_depth += 1
            elif "card-horizontal" in classes:
                self._card_depth = 1
                self._card_title, self._card_url = "", ""
        if tag == "a":
            self._anchor_depth = 1
            self._anchor_text = []
            self._anchor_href = at.get("href", "") or ""
            self._anchor_classes = classes
        elif self._anchor_depth:
            self._anchor_depth += 1
        if (tag == "article" and "template-tablon-de-anuncios-detail" in classes.split()) or (
            tag == "div" and "asset-content" in classes.split()
        ):
            self._in_content = True
            self._content_depth += 1
        elif self._in_content:
            self._content_depth += 1
        if tag == "span" and ("date" in classes.split() or "text-metadata" in classes.split()):
            self._date_depth = 1
            self._date_text = []
        elif self._date_depth:
            self._date_depth += 1

    def handle_data(self, data: str) -> None:
        if self._anchor_depth:
            self._anchor_text.append(data)
        if self._in_content:
            self._content_text.append(data)
        if self._date_depth:
            self._date_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self._anchor_depth:
            self._anchor_depth -= 1
            if self._anchor_depth == 0:
                title = _clean("".join(self._anchor_text))
                href = self._anchor_href
                if "card-title" in self._anchor_classes and title and _ASSET.search(href):
                    self._card_title, self._card_url = title, href
                if self._in_content and href and title and not href.startswith("#"):
                    self.attachments.append({"titulo": title, "url": href})
                label = (title + " " + self._anchor_classes).lower()
                if re.search(r"\b(next|siguiente|›|»|→)\b", label) or "pagination" in self._anchor_classes:
                    self.next_links.append(href)
        if self._date_depth:
            self._date_depth -= 1
            if self._date_depth == 0:
                value = _clean("".join(self._date_text))
                if value:
                    self._dates.append(value)
        if self._in_content:
            self._content_depth -= 1
            if self._content_depth <= 0:
                self._in_content = False
        if tag == "div" and self._card_depth:
            self._card_depth -= 1
            if self._card_depth == 0 and self._card_url:
                self.cards.append({"titulo": self._card_title, "url": self._card_url})


def parse_archive_page(source: str, page_url: str = ARCHIVE_URL) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one official archive/listing page; suitable for deterministic tests."""
    parser = _ArchiveParser()
    parser.feed(source)
    cards: list[dict[str, Any]] = []
    seen: set[str] = set()
    for card in parser.cards:
        target = urljoin(page_url, card["url"])
        parsed = urlparse(target)
        match = _ASSET.search(parsed.path)
        if parsed.scheme != "https" or parsed.hostname != WEB_HOST or not match or target in seen:
            continue
        seen.add(target)
        aid = match.group(1)
        cards.append({"id": f"peraleda-web-{aid}", "fuente": "web_municipal_archive",
                      "documento_id": aid, "titulo": card["titulo"], "url": target,
                      "fuente_url": page_url, "fecha_publicacion": None,
                      "adjuntos": [], "descripcion": None})
    next_page = None
    for candidate in parser.next_links:
        target = urljoin(page_url, candidate)
        if urlparse(target).hostname == WEB_HOST and target != page_url:
            next_page = target
            break
    return cards, next_page


def _enrich_archive_record(record: dict[str, Any], source: str) -> dict[str, Any]:
    parser = _ArchiveParser()
    parser.feed(source)
    if parser._dates:
        record["fecha_publicacion"] = _iso_date(parser._dates[0])
    content = _clean(" ".join(parser._content_text))
    if content:
        title = record["titulo"]
        for remove in (title, "Enlaces", "Adjunto"):
            content = content.replace(remove, " ")
        content = _clean(content)
        for value in parser._dates:
            content = content.replace(value, " ")
        content = _clean(content)
        record["descripcion"] = content[:10000] or None
    attachments = []
    for link in parser.attachments:
        target = urljoin(record["url"], link["url"])
        if urlparse(target).scheme in ("http", "https"):
            attachments.append({"titulo": link["titulo"], "url": target})
    record["adjuntos"] = attachments
    return record


def _fetch(url: str, *, timeout: float = 35) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status} for {url}")
        body = response.read(3_000_001)
        if len(body) > 3_000_000:
            raise OSError(f"Response exceeded 3 MB: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


def read_municipal_archive(
    *, fetch: Callable[[str], str] = _fetch, max_pages: int = MAX_ARCHIVE_PAGES,
) -> BoardResult:
    rows: dict[str, dict[str, Any]] = {}
    visited: set[str] = set()
    pending = ARCHIVE_URL
    truncated = False
    while pending and len(visited) < max_pages:
        page_url = pending
        if page_url in visited:
            truncated = True
            break
        visited.add(page_url)
        try:
            source = fetch(page_url)
        except Exception:
            truncated = True
            break
        page_rows, next_page = parse_archive_page(source, page_url)
        if not page_rows:
            # A source-confirmed empty listing can be complete; malformed HTML cannot.
            if not re.search(r"no (se han encontrado|hay) anuncios|sin anuncios", _clean(source), re.I):
                truncated = True
            break
        for record in page_rows:
            try:
                detail = fetch(record["url"])
                rows.setdefault(record["id"], _enrich_archive_record(record, detail))
            except Exception:
                rows.setdefault(record["id"], record)
                truncated = True
        pending = next_page
    if pending and len(visited) >= max_pages:
        truncated = True
    return BoardResult(board_url=ARCHIVE_URL, anuncios=list(rows.values()),
                       clicks=max(0, len(visited) - 1), truncated=truncated)


def _dedupe(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen_sources: dict[tuple[str, str | None], set[str]] = {}
    for row in records:
        title = " ".join(str(row.get("titulo") or "").casefold().split())
        key = (title, row.get("fecha_publicacion"))
        source = str(row.get("fuente_registro") or row.get("fuente") or "")
        previous_sources = seen_sources.setdefault(key, set())
        # Collapse an item mirrored by both official portals, while preserving
        # separate records within one source even when their titles and dates match.
        if previous_sources and source not in previous_sources:
            continue
        previous_sources.add(source)
        out.append(row)
    return out


class PeraledaDeLaMataAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        # board_url in the manifest is the official Gestiona board. The CMS
        # Tablón is a distinct, official historical archive and is included too.
        failed_source = False
        try:
            current = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        except Exception:
            current = BoardResult(board_url=board_url, anuncios=[], clicks=0, truncated=True)
            failed_source = True
        try:
            archive = read_municipal_archive()
        except Exception:
            archive = BoardResult(board_url=ARCHIVE_URL, anuncios=[], clicks=0, truncated=True)
            failed_source = True
        for row in current.anuncios:
            row.setdefault("fuente_registro", "sede_gestiona")
            row.setdefault("fuente_url", board_url)
        for row in archive.anuncios:
            row.setdefault("fuente_registro", "archivo_web_municipal")
        return BoardResult(board_url=board_url,
                           anuncios=_dedupe(current.anuncios + archive.anuncios),
                           clicks=current.clicks + archive.clicks,
                           truncated=failed_source or current.truncated or archive.truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified municipal planning register or reliable planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
