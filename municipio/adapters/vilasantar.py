"""Public notice board reader for the Concello de Vilasantar e-sede."""
from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sede.vilasantar.gal/sxc/gl/informacion/"
USER_AGENT = "homes-municipio-vilasantar/1.0"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso(value: str) -> str | None:
    m = _DATE.search(value)
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError:
        return None


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cards: list[dict[str, str]] = []
        self.pages: set[str] = set()
        self._card: dict[str, str] | None = None
        self._tag = ""
        self._capture = False
        self._buf: list[str] = []
        self._depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        if tag == "a" and "page-link" in classes and attrs.get("href"):
            self.pages.add(attrs["href"])
        if tag == "div" and "noticia" in classes:
            self._card, self._depth = {"url": ""}, 1
        elif self._card is not None and tag == "div":
            self._depth += 1
        if self._card is not None and tag == "a":
            self._card["url"] = attrs.get("href", "")
            self._capture, self._tag, self._buf = True, "titulo", []
        elif self._card is not None and tag == "p":
            self._capture, self._tag, self._buf = True, ("fecha" if "fecha" in classes else "texto"), []

    def handle_data(self, data):
        if self._capture:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if self._capture and ((tag == "a" and self._tag == "titulo") or (tag == "p" and self._tag != "titulo")):
            value = " ".join("".join(self._buf).split())
            if self._card is not None and value:
                self._card[self._tag] = value
            self._capture = False
        if self._card is not None and tag == "div":
            self._depth -= 1
            if self._depth <= 0:
                if self._card.get("titulo"):
                    self.cards.append(self._card)
                self._card = None


class _Detail(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.text: list[str] = []
        self._capture = False
        self._article = False
        self._article_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div" and "article" in attrs.get("class", "").split():
            self._article, self._article_depth = True, 1
        elif tag == "div" and self._article:
            self._article_depth += 1
        if self._article and tag in ("p", "h1", "h2", "h3", "li"):
            self._capture = True
        if self._article and tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])

    def handle_data(self, data):
        if self._capture and data.strip():
            self.text.append(" ".join(data.split()))

    def handle_endtag(self, tag):
        if self._article and tag in ("p", "h1", "h2", "h3", "li"):
            self._capture = False
        if tag == "div" and self._article:
            self._article_depth -= 1
            if self._article_depth <= 0:
                self._article = False


def parse_list_page(source: str, page_url: str) -> tuple[list[dict[str, Any]], set[str], bool]:
    parser = _Page()
    parser.feed(source)
    results = []
    for card in parser.cards:
        title = card.get("texto", "").strip()
        if not title:
            continue
        source_url = urljoin(page_url, card.get("url", ""))
        category = card.get("titulo", "").strip()
        identity = source_url
        results.append({
            "id": "vilasantar-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
            "fuente": "tablon_municipal", "url": source_url, "url_fuente": page_url,
            "titulo": title, "categoria": category or None,
            "fecha_publicacion": _iso(card.get("fecha", "")),
        })
    capped = "100 anuncios máis recentes" in html.unescape(source).lower() or "100 anuncios más recientes" in html.unescape(source).lower()
    return results, {urljoin(page_url, p) for p in parser.pages}, capped


def parse_detail(source: str, detail_url: str) -> dict[str, Any]:
    parser = _Detail()
    parser.feed(source)
    text = " ".join(parser.text)
    # The e-sede may place its digitally sealed receipt just after the article
    # container; retain every official Tablon download linked by the detail.
    hrefs = set(parser.links)
    hrefs.update(re.findall(r"href=['\"]([^'\"]+)['\"]", source, re.I))
    files = sorted({urljoin(detail_url, u) for u in hrefs
                    if "/recursos/downloads/Tablon/" in u
                    and re.search(r"\.(pdf|docx?|odt|xlsx?|zip)(?:$|\?)", u, re.I)})
    expediente = re.search(r"\bEXP(?:EDIENTE)?\s*:\s*([^\s]+)", text, re.I)
    return {"descripcion": text or None, "expediente": expediente.group(1) if expediente else None,
            "adjuntos": files or None}


class VilasantarAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://vilasantar.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        fetch: Callable[[str], str] = self.config.get("fetch") or self._fetch
        first_url = board_url
        pending = [first_url]
        visited: set[str] = set()
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        max_pages = int(self.config.get("max_pages", 100))
        while pending and len(visited) < max_pages:
            url = pending.pop(0)
            if url in visited:
                continue
            visited.add(url)
            try:
                page = fetch(url)
            except Exception:
                truncated = True
                continue
            rows, pages, capped = parse_list_page(page, url)
            # The site's maximum of 100 recent notices is not the complete archive.
            truncated = truncated or capped
            if not rows:
                truncated = True
            for row in rows:
                records.setdefault(row["id"], row)
            pending.extend(sorted(
                p for p in pages if p not in visited and p not in pending
                and not (first_url.endswith("/informacion/") and p.endswith("?page=1"))
            ))
        if pending:
            truncated = True
        for row in records.values():
            try:
                row.update(parse_detail(fetch(row["url"]), row["url"]))
            except Exception:
                truncated = True
        return BoardResult(board_url=first_url, anuncios=list(records.values()), clicks=max(0, len(visited)-1), truncated=truncated)

    def _fetch(self, url: str) -> str:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Vilasantar e-sede page exceeds 2 MB")
            return body.decode(response.headers.get_content_charset() or "utf-8", "replace")

    # This municipality's registered shared source is notices only. Keep the
    # standard adapter contract present; projects/licences are disabled in manifest.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No reliable current planning feed; official PXOM page is a static reference/archive")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path, reason: str) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
