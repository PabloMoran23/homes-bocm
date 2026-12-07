"""Capture the official Ullà notice board and its official municipal gazette mirror."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://ajulla.org/seu-electronica/tauler-danuncis-2/"
EDICTES = "https://ajulla.org/seu-electronica/edictes/"
MONTHS = {name: n for n, name in enumerate("gener febrer març abril maig juny juliol agost setembre octubre novembre desembre".split(), 1)}


def _clean(text: str) -> str:
    return " ".join(text.split()).strip()


class _Page(HTMLParser):
    """Extract notice blocks from the municipal WordPress pages."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tag_stack: list[str] = []
        self.current: dict[str, Any] | None = None
        self.records: list[dict[str, Any]] = []
        self.text: list[str] = []
        self.href = ""
        self.title = ""
        self.anchor_text: list[str] = []
        self.in_article = False
        self.strong = False
        self.strong_parts: list[str] = []
        self.split_paragraphs = False
        self.feed_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs = dict(attrs)
        if tag == "div" and "hungryfeed_item" in (attrs.get("class") or "").split() and self.current is None:
            self.current = {"links": [], "parts": []}
            self.feed_depth = 1
        elif tag == "div" and self.feed_depth:
            self.feed_depth += 1
        if tag == "article":
            self.in_article = True
            self.current = {"links": [], "parts": []}
        elif tag == "p" and self.current is None:
            self.current = {"links": [], "parts": []}
        if tag == "a":
            self.href = attrs.get("href") or ""
            self.anchor_text = []
        if tag in ("strong", "b"):
            self.strong = True
            self.strong_parts = []
        if self.current is not None and tag in ("p", "li"):
            self.text = []

    def handle_data(self, data: str) -> None:
        if self.current is not None:
            self.text.append(data)
            self.current["parts"].append(data)
        if self.href:
            self.anchor_text.append(data)
        if self.strong:
            self.strong_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.current is not None and self.href:
            self.current["links"].append((self.href, _clean(" ".join(self.anchor_text))))
            self.href, self.anchor_text = "", []
        if tag in ("strong", "b") and self.strong:
            self.current["strong"] = _clean(" ".join(self.strong_parts)) if self.current is not None else ""
            self.strong = False
        if tag in ("p", "li") and self.current is not None:
            self.text = []
        if tag == "p" and self.current is not None and (not self.in_article or self.split_paragraphs):
            self._finish()
        if tag == "article" and self.current is not None:
            self._finish()
            self.in_article = False
        if tag == "div" and self.feed_depth:
            self.feed_depth -= 1
            if self.feed_depth == 0 and self.current is not None:
                self._finish()

    def _finish(self) -> None:
        block = self.current or {}
        text = _clean(" ".join(block.get("parts", [])))
        links = block.get("links", [])
        docs = [{"titulo": title, "url": href} for href, title in links if title and urlparse(href).scheme in ("http", "https")]
        if text or docs:
            self.records.append({"text": text, "documents": docs, "strong": block.get("strong", "")})
        self.current = None


def _parse_date(text: str) -> str | None:
    m = re.search(r"(?:dijous|dilluns|dimarts|dimecres|divendres|dissabte|diumenge)?\s*(\d{1,2})\s+de\s+(\w+)\s+del?\s+(\d{4})", text, re.I)
    if not m or m.group(2).lower() not in MONTHS:
        return None
    try:
        return date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    except ValueError:
        return None


def parse_page(html: str, source_url: str) -> list[dict[str, Any]]:
    parsed = _Page()
    parsed.split_paragraphs = source_url == EDICTES
    parsed.feed(html)
    out: dict[str, dict[str, Any]] = {}
    for block in parsed.records:
        text = block["text"]
        docs = block["documents"]
        # The current board's first item is a notice with a bundle of documents;
        # later links and the municipal edicts page are individually published notices.
        if source_url == BOARD:
            title_match = re.search(r"Exposició pública[^.]*", block.get("strong", ""), re.I)
            groups = [(title_match.group(0), docs, _parse_date(text))] if title_match else []
            groups.extend((d["titulo"], [d], _parse_date(text)) for d in docs
                          if d["titulo"] and "/iflex/" not in d["url"].lower()
                          and "anunci-3.pdf" not in d["url"].lower())
        else:
            groups = [(d["titulo"], [d], _parse_date(text)) for d in docs if d["titulo"]]
        for title, attachments, published in groups:
            matching = [d for d in attachments if d["url"].startswith(("https://", "http://"))]
            url = matching[0]["url"] if matching else source_url
            identity = url if url != source_url else title
            rid = "ulla-notice-" + hashlib.sha256((source_url + "|" + identity).encode()).hexdigest()[:20]
            row = {"id": rid, "fuente": "ajuntament_ulla", "url": url, "titulo": _clean(title),
                   "descripcion": text or None, "fecha_publicacion": published,
                   "categoria": None, "procedimiento": None, "expediente": None,
                   "adjuntos": matching}
            out.setdefault(rid, row)
    return list(out.values())


class UllaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://ajulla.org")

    @staticmethod
    def parse_page(html: str, source_url: str) -> list[dict[str, Any]]:
        return parse_page(html, source_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        records: dict[str, dict[str, Any]] = {}
        # The site links the AOC e-TAULER client as well; its public URL returns
        # only an empty SPA shell in this environment, so that parallel board is a gap.
        truncated = True
        pages = 0
        # The municipality publishes the current electronic board and a separate
        # official archive of municipal edicts; both are queried without filters.
        for source in (board_url, EDICTES):
            request = Request(source, headers={"User-Agent": "homes-municipio-ulla/1.0"})
            try:
                with urlopen(request, timeout=30) as response:
                    payload = response.read(4_000_001)
                    if len(payload) > 4_000_000:
                        truncated = True
                        continue
                    html = payload.decode(response.headers.get_content_charset() or "utf-8", "replace")
                pages += 1
                for row in parse_page(html, source):
                    records.setdefault(row["id"], row)
            except Exception:
                truncated = True
        if not pages:
            raise RuntimeError(f"Ullà official notice pages inaccessible: {board_url} and {EDICTES}")
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=pages - 1, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]: return {"status": "ok", "rows": 0}
    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]: return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]: return {"status": "ok", "rows": 0}
    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]: return self.backfill_proyectos(out_jsonl)
