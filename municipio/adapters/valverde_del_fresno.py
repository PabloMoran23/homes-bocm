"""Public notice capture for Valverde del Fresno.

The official Gestiona board is read with the project's shared session-aware
reader. The municipal website also publishes a dedicated public archive of
municipal notices; its linked entries are unioned with the current board.
"""
from __future__ import annotations

import hashlib
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://www.valverdedelfresno.es/tablon-de-anuncios/"
ARCHIVE_CAP = 100
PAGE_CAP = 20


class _ArchiveParser(HTMLParser):
    """Extract the public archive cards and any exposed page navigation."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[dict[str, str]] = []
        self.next_pages: list[str] = []
        self._active: dict[str, str] | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {key: value or "" for key, value in attrs}
        href = attr.get("href", "")
        if tag == "a" and "card-title" in attr.get("class", "").split():
            self._active = {"url": href, "title": attr.get("title", "")}
            self._text = []
        if tag == "a" and re.search(r"(?:_cur=|[?&]page=)", href):
            self.next_pages.append(href)

    def handle_data(self, data: str) -> None:
        if self._active is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._active is not None:
            title = " ".join("".join(self._text).split())
            title = title or self._active["title"].removeprefix("Ir a ")
            if title and self._active["url"]:
                self.cards.append({"title": title, "url": self._active["url"]})
            self._active = None
            self._text = []


class _DetailParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.date_parts: list[str] = []
        self.links: list[str] = []
        self.in_date = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {key: value or "" for key, value in attrs}
        if tag == "span" and "date" in attr.get("class", "").split():
            self.in_date = True
        if tag == "a" and "link" in attr.get("class", "").split():
            href = attr.get("href", "")
            if href.startswith(("http://", "https://")):
                self.links.append(href)

    def handle_data(self, data: str) -> None:
        if self.in_date:
            self.date_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "span" and self.in_date:
            self.in_date = False


_MONTHS = {
    name: number for number, name in enumerate(
        "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1
    )
}


def _detail_metadata(page: str) -> dict[str, Any]:
    parser = _DetailParser()
    parser.feed(page)
    date_text = " ".join("".join(parser.date_parts).split()).lower()
    match = re.search(r"(\d{1,2})\s+([a-záéíóú]+)\s+(\d{4})", date_text)
    date_iso = None
    if match and match.group(2) in _MONTHS:
        try:
            from datetime import date
            date_iso = date(int(match.group(3)), _MONTHS[match.group(2)], int(match.group(1))).isoformat()
        except ValueError:
            pass
    return {"fecha_publicacion": date_iso, "adjuntos": list(dict.fromkeys(parser.links))}


def parse_archive_page(page: str, page_url: str = ARCHIVE_URL) -> tuple[list[dict[str, str]], list[str]]:
    parser = _ArchiveParser()
    parser.feed(page)
    cards = []
    seen: set[str] = set()
    for card in parser.cards:
        url = urljoin(page_url, card["url"])
        if url in seen:
            continue
        seen.add(url)
        cards.append({"title": card["title"], "url": url})
    return cards, [urljoin(page_url, link) for link in parser.next_pages]


def _read_archive(url: str) -> tuple[list[dict[str, Any]], int, bool]:
    rows: dict[str, dict[str, Any]] = {}
    queue = [url]
    visited: set[str] = set()
    truncated = False
    detail_pages = 0
    while queue and len(visited) < PAGE_CAP and len(rows) < ARCHIVE_CAP:
        page_url = queue.pop(0)
        if page_url in visited:
            continue
        visited.add(page_url)
        request = Request(page_url, headers={"User-Agent": "homes-municipio-valverde-del-fresno/1.0"})
        with urlopen(request, timeout=30) as response:
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                truncated = True
                break
            charset = response.headers.get_content_charset() or "utf-8"
        cards, next_pages = parse_archive_page(raw.decode(charset, "replace"), page_url)
        for card in cards:
            identity = urlparse(card["url"]).path.rstrip("/").rsplit("/", 1)[-1]
            stable = "valverde-web-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
            row: dict[str, Any] = {
                "id": stable,
                "fuente": "archivo_web_municipal",
                "sede": "www.valverdedelfresno.es",
                "documento_id": identity,
                "url": card["url"],
                "titulo": card["title"],
            }
            try:
                detail_request = Request(card["url"], headers={"User-Agent": "homes-municipio-valverde-del-fresno/1.0"})
                with urlopen(detail_request, timeout=30) as detail_response:
                    detail_raw = detail_response.read(2_000_001)
                    if len(detail_raw) > 2_000_000:
                        truncated = True
                    else:
                        detail_charset = detail_response.headers.get_content_charset() or "utf-8"
                        row.update(_detail_metadata(detail_raw.decode(detail_charset, "replace")))
                    detail_pages += 1
            except OSError:
                truncated = True
            rows.setdefault(stable, row)
        queue.extend(link for link in next_pages if link not in visited and link not in queue)
    if queue or len(visited) >= PAGE_CAP or len(rows) >= ARCHIVE_CAP:
        truncated = True
    return list(rows.values()), len(visited) + detail_pages, truncated


class ValverdeDelFresnoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://valverdedelfresno.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        current = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        try:
            archive_rows, archive_pages, archive_truncated = _read_archive(ARCHIVE_URL)
        except Exception:  # Keep the readable Gestiona notices if the mirror fails.
            archive_rows, archive_pages, archive_truncated = [], 0, True
        by_id = {row["id"]: row for row in current.anuncios}
        by_id.update({row["id"]: row for row in archive_rows})
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=current.clicks + archive_pages,
            truncated=current.truncated or archive_truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable municipal planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
