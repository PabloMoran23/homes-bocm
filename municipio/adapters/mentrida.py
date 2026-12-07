"""All-public-notice capture for Méntrida's municipal and Gestiona boards."""
from __future__ import annotations

import hashlib
import re
import time
from datetime import date
from html.parser import HTMLParser
from typing import Any, Callable
from urllib.parse import parse_qs, quote, urlencode, urljoin, urlparse, urlunparse

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://www.mentrida.es/ayuntamiento/tabl%C3%B3n-de-anuncios-y-bandos"
GESTIONA_URL = "https://mentrida.sedelectronica.es/board/"
MAX_PAGES = 100
PAGE_SIZE = 10
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
DATE_RE = re.compile(r"\b(\d{1,2})\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+(\d{4})\b", re.I)


def _iso_date(text: str) -> str | None:
    match = DATE_RE.search(text or "")
    if not match:
        return None
    try:
        return date(int(match.group(3)), MONTHS[match.group(2).lower()], int(match.group(1))).isoformat()
    except ValueError:
        return None


class _ListParser(HTMLParser):
    """Find municipal notice detail links and their displayed publication dates."""

    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.links: list[dict[str, Any]] = []
        self.anchor: dict[str, Any] | None = None
        self.text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            target = urljoin(self.base_url, attrs["href"])
            parsed = urlparse(target)
            if ((parsed.hostname or "").lower() in {"www.mentrida.es", "mentrida.es"}
                    and "/ayuntamiento/tabl" in parsed.path.lower()
                    and re.search(r"/\d+-[^/]+$", parsed.path)):
                self.anchor = {"url": target.split("#", 1)[0], "title": ""}
                self.text_parts = []

    def handle_data(self, data: str):
        if self.anchor is not None:
            self.text_parts.append(data)

    def handle_endtag(self, tag: str):
        if tag == "a" and self.anchor is not None:
            title = " ".join(" ".join(self.text_parts).split())
            if title:
                self.anchor["title"] = title
                self.links.append(self.anchor)
            self.anchor = None
            self.text_parts = []


class _DetailParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.parts: list[str] = []
        self.all_text: list[str] = []
        self.skip_depth = 0
        self.current_link: dict[str, str] | None = None
        self.attachments: list[dict[str, str]] = []
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs):
        attrs = dict(attrs)
        if tag in {"script", "style", "nav", "header", "footer", "noscript"}:
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
        classes = attrs.get("class", "").split()
        if tag in {"h1", "h2"} and (tag == "h1" or "page-header" in classes):
            self.in_title = True
        if tag == "a" and attrs.get("href"):
            url = attrs["href"]
            self.current_link = {"url": url, "text": ""}

    def handle_data(self, data):
        if self.skip_depth:
            return
        if self.in_title:
            self.parts.append(data)
        self.all_text.append(data)
        if self.current_link is not None:
            self.current_link["text"] += data

    def handle_endtag(self, tag):
        if self.skip_depth:
            if tag in {"script", "style", "nav", "header", "footer", "noscript"}:
                self.skip_depth -= 1
            return
        if tag in {"h1", "h2"} and self.in_title:
            self.title = " ".join(" ".join(self.parts).split())
            self.parts = []
            self.in_title = False
        if tag == "a" and self.current_link is not None:
            href = self.current_link["url"]
            label = " ".join(self.current_link["text"].split())
            self.links.append(href)
            if re.search(r"\.pdf(?:\?|$)|document|descarg|adjunto", href + " " + label, re.I):
                self.attachments.append({"titulo": label or "Documento adjunto", "url": href})
            self.current_link = None


def parse_list_page(html: str, page_url: str) -> list[dict[str, Any]]:
    parser = _ListParser(page_url)
    parser.feed(html)
    found: dict[str, dict[str, Any]] = {}
    for rec in parser.links:
        key = rec["url"]
        found.setdefault(key, rec)
    return list(found.values())


def _next_url(url: str, start: int) -> str:
    parts = urlparse(url)
    query = parse_qs(parts.query, keep_blank_values=True)
    query["start"] = [str(start)]
    return urlunparse(parts._replace(query=urlencode(query, doseq=True)))


def _municipal_records(url: str, *, fetch: Callable[[str], requests.Response], sleep: Callable[[float], None], max_pages: int) -> tuple[list[dict[str, Any]], int, bool]:
    rows: dict[str, dict[str, Any]] = {}
    visited: set[str] = set()
    truncated = False
    for page_no in range(max_pages):
        page_url = url if page_no == 0 else _next_url(url, page_no * PAGE_SIZE)
        if page_url in visited:
            truncated = True
            break
        visited.add(page_url)
        try:
            response = fetch(page_url)
            response.raise_for_status()
        except Exception:
            truncated = True
            break
        records = parse_list_page(response.text, page_url)
        if page_no == 0 and not records:
            # A denial page or unexpected template is not proof of an empty board.
            truncated = True
            break
        if not records:
            break
        previous_count = len(rows)
        for item in records:
            rows.setdefault(item["url"], item)
        if len(rows) == previous_count:
            truncated = True
            break
        sleep(0.2)
    else:
        truncated = True

    output = []
    for detail_url, item in rows.items():
        record: dict[str, Any] = {
            "id": "mentrida-web-" + hashlib.sha256(detail_url.encode()).hexdigest()[:20],
            "fuente": "web_municipal", "url": detail_url,
            "titulo": item["title"], "categoria": "Tablón de anuncios y Bandos",
            "fecha_publicacion": _iso_date(item["title"]), "adjuntos": [],
        }
        try:
            response = fetch(detail_url)
            response.raise_for_status()
            detail = _DetailParser()
            detail.feed(response.text)
            body_text = " ".join(" ".join(detail.all_text).split())
            pub_date = _iso_date(body_text)
            if pub_date:
                record["fecha_publicacion"] = pub_date
            record["adjuntos"] = [{**a, "url": urljoin(detail_url, a["url"])} for a in detail.attachments]
            record["descripcion"] = body_text[:5000] or None
            record["procedimiento"] = None
        except Exception:
            # The list record remains useful; detail failure makes the result partial.
            truncated = True
        output.append(record)
    return output, len(visited), truncated


class MentridaAyuntamientoAdapter(AyuntamientoAdapter):
    """Captures the municipal Joomla notice archive plus Gestiona notices."""

    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.mentrida.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        user_agent = self.config.get("user_agent", "homes-municipio-mentrida/1.0")
        session = requests.Session()
        session.headers.update({"User-Agent": user_agent, "Accept": "text/html,application/xhtml+xml"})

        def fetch(url: str):
            return session.get(url, timeout=30)

        municipal, pages, municipal_truncated = _municipal_records(
            board_url or BOARD_URL, fetch=fetch, sleep=time.sleep, max_pages=MAX_PAGES,
        )
        try:
            gestiona = read_board(self.config.get("gestiona_board_url", GESTIONA_URL), delay_s=float(self.config.get("request_delay_s", 0.4)))
        except Exception:
            gestiona = BoardResult(board_url=GESTIONA_URL, anuncios=[], clicks=0, truncated=True)
        unique: dict[str, dict[str, Any]] = {}
        for item in [*municipal, *gestiona.anuncios]:
            unique.setdefault(str(item["id"]), item)
        # Exposed metadata is useful to local audits; the shared runner persists
        # the source rows and complete/truncated state as usual.
        self.last_capture = {"municipal_pages": pages, "municipal_rows": len(municipal), "gestiona_clicks": gestiona.clicks}
        return BoardResult(
            board_url=board_url or BOARD_URL, anuncios=list(unique.values()),
            clicks=pages + gestiona.clicks,
            truncated=municipal_truncated or gestiona.truncated,
        )

    def backfill_licencias(self, out_jsonl):
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
