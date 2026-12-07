"""Reader for the Diputación da Coruña hosted Cerdido e-board."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sede.cerdido.es/sxc/es/informacion/tablon/index.html"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{2,4})")


def _iso(value: str) -> str | None:
    match = _DATE.search(value)
    if not match:
        return None
    d, m, y = map(int, match.groups())
    if y < 100:
        y += 2000
    try:
        return date(y, m, d).isoformat()
    except ValueError:
        return None


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.announcements: list[dict[str, str]] = []
        self.pages: set[int] = set()
        self.links: list[tuple[str, str]] = []
        self._block = False
        self._tag = ""
        self._buf: list[str] = []
        self._current: dict[str, str] | None = None
        self._anchor: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag == "div" and "noticia" in classes:
            self._block, self._current = True, {}
        if tag == "a":
            href = a.get("href") or ""
            if self._block and "ANUNCIO" in href.upper():
                self._anchor = {"href": href, "text": ""}
            elif not self._block:
                self._anchor = {"href": href, "text": ""}
            m = re.search(r"[?&]page=(\d+)", href)
            if m:
                self.pages.add(int(m.group(1)))
        if self._block and tag in ("h3", "p"):
            self._tag, self._buf = ("h3" if tag == "h3" else ("fecha" if "fecha" in (a.get("class") or "") else "texto")), []

    def handle_data(self, data: str) -> None:
        if self._tag:
            self._buf.append(data)
        if self._anchor is not None:
            self._anchor["text"] += data

    def handle_endtag(self, tag: str) -> None:
        if self._tag and tag in ("h3", "p"):
            value = " ".join("".join(self._buf).split())
            if self._current is not None and value:
                self._current[self._tag] = value
            self._tag = ""
        if tag == "a" and self._anchor is not None:
            self.links.append((self._anchor["text"].strip(), self._anchor["href"]))
            if self._current is not None and self._block:
                self._current["url"] = self._anchor["href"]
            self._anchor = None
        if tag == "div" and self._block:
            if self._current and self._current.get("url"):
                self.announcements.append(self._current)
            self._current, self._block = None, False


def _fetch(url: str) -> str:
    req = Request(url, headers={"User-Agent": "homes-municipio-cerdido/1.0"})
    with urlopen(req, timeout=40) as response:
        data = response.read(4_000_001)
        if len(data) > 4_000_000:
            raise ValueError(f"respuesta demasiado grande: {url}")
        return data.decode(response.headers.get_content_charset() or "utf-8", "replace")


class CerdidoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sede.cerdido.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        first = _fetch(board_url)
        parser = _Page(); parser.feed(first)
        if not parser.announcements and "Tablón de anuncios" not in first:
            raise ValueError(f"respuesta no reconocida del tablón: {board_url}")
        pages = {1, *parser.pages}
        # Follow every numbered archive page, including numbers discovered on
        # later pages. Bound the walk and retain already read rows on failures.
        visited = {1}
        truncated = False
        while (pending := sorted(pages - visited)) and len(visited) < 100:
            n = pending[0]
            try:
                html = _fetch(f"{board_url}?page={n}")
            except Exception:
                truncated = True
                visited.add(n)
                continue
            p = _Page(); p.feed(html)
            parser.announcements.extend(p.announcements)
            visited.add(n)
            pages.update(p.pages)
        # Deduplicate list entries, enrich from detail pages with source title,
        # attachments and dates where the official article gives them.
        records: dict[str, dict[str, Any]] = {}
        for item in parser.announcements:
            article_url = urljoin(board_url, item["url"])
            detail = _Page()
            try:
                detail.feed(_fetch(article_url))
            except Exception:
                truncated = True
            links = [(label, urljoin(article_url, href)) for label, href in detail.links]
            title = item.get("texto") or item.get("h3") or (links[0][0] if links else "Anuncio municipal")
            published = _iso(item.get("fecha", ""))
            identity = article_url
            record = {
                "id": "cerdido-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
                "fuente": "tablon_cerdido", "url": article_url,
                "titulo": title, "fecha_publicacion": published,
                "categoria": item.get("h3"),
                "adjuntos": [{"titulo": label, "url": href} for label, href in links if "/downloads/Tablon/" in href],
            }
            records.setdefault(record["id"], record)
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, len(visited)-1), truncated=truncated or bool(pages-visited))

    # This capture has no independently verified municipal planning inventory.
    # The portal contract still requires these methods when loaded by the runner.
    def backfill_licencias(self, out_jsonl): return {"status": "skipped", "rows": 0}
    def update_licencias(self, out_jsonl, state_path): return {"status": "skipped", "rows": 0}
    def backfill_proyectos(self, out_jsonl): return {"status": "skipped", "rows": 0}
    def update_proyectos(self, out_jsonl, state_path): return {"status": "skipped", "rows": 0}
