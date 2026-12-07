"""Public notice board and SIOTUGA planning inventory for Val do Dubra."""
from __future__ import annotations

import hashlib
import html
import re
import time
from dataclasses import dataclass
from datetime import date, datetime
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlencode, urljoin, urlparse
from urllib.request import Request, urlopen
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.valdodubra.gal/sxc/gl/informacion/tablon/index.html"
PLANNING_URL = "https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES"
USER_AGENT = "homes-municipio-val-do-dubra/1.0"
_TIMEOUT = 35
_MAX_ARCHIVE_SPLITS = 128


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def _iso_date(value: str) -> str | None:
    value = _clean(value)
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except (ValueError, AttributeError):
            pass
    return None


class _Cards(HTMLParser):
    """Extract announcement cards and public numeric pager links."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cards: list[dict[str, Any]] = []
        self.pages: set[int] = set()
        self._card: dict[str, Any] | None = None
        self._depth = 0
        self._tag_stack: list[str] = []
        self._capture: str | None = None
        self._capture_depth = 0
        self._parts: list[str] = []
        self._a_href = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag == "a" and "page-link" in classes:
            match = re.search(r"[?&]page=(\d+)", a.get("href") or "")
            if match:
                self.pages.add(int(match.group(1)))
        if tag == "div" and "noticia" in classes:
            self._card = {"url": a.get("data-url") or ""}
            self._depth = 1
            self._tag_stack = [tag]
            return
        if self._card is None:
            return
        self._tag_stack.append(tag)
        if tag == "a" and not self._card.get("url"):
            self._a_href = a.get("href") or ""
            self._capture = "title"
            self._capture_depth = len(self._tag_stack)
            self._parts = []
        elif tag == "p" and "fecha" in classes:
            self._capture = "date"
            self._capture_depth = len(self._tag_stack)
            self._parts = []
        elif tag == "p":
            self._capture = "description"
            self._capture_depth = len(self._tag_stack)
            self._parts = []

    def handle_data(self, data: str) -> None:
        if self._card is not None and self._capture:
            self._parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self._card is None:
            return
        if self._capture and self._tag_stack and len(self._tag_stack) == self._capture_depth and tag == self._tag_stack[-1]:
            text = _clean(" ".join(self._parts))
            if self._capture == "title":
                self._card["title"] = text
                self._card["url"] = self._a_href
            elif self._capture == "date":
                self._card["fecha_publicacion"] = _iso_date(text)
                self._card["fecha_fuente"] = text
            elif self._capture == "description" and text and not self._card.get("descripcion"):
                self._card["descripcion"] = text
            self._capture = None
            self._parts = []
        if self._tag_stack:
            self._tag_stack.pop()
        if tag == "div" and not self._tag_stack:
            if self._card.get("title") and self._card.get("url"):
                self.cards.append(self._card)
            self._card = None


class _Detail(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[dict[str, str]] = []
        self.paragraphs: list[str] = []
        self.heading = ""
        self.summary = ""
        self._a: dict[str, str] | None = None
        self._capture: str | None = None
        self._depth = 0
        self._stack: list[str] = []
        self._parts: list[str] = []
        self._article_level: int | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag not in {"br", "img", "input", "hr", "meta", "link"}:
            self._stack.append(tag)
        if tag == "div" and "article" in classes:
            self._article_level = len(self._stack)
        if tag == "a" and a.get("href"):
            self._a = {"href": a["href"] or "", "title": a.get("title") or ""}
            self._capture = "link"
            self._depth = len(self._stack)
            self._parts = []
        elif tag in {"p", "h2", "h3"}:
            if tag in {"h2", "h3"}:
                self._capture = "heading"
            elif "top40" in classes:
                self._capture = "summary"
            elif self._article_level is not None:
                self._capture = "paragraph"
            else:
                self._capture = None
            if self._capture:
                self._depth = len(self._stack)
                self._parts = []

    def handle_data(self, data: str) -> None:
        if self._capture:
            self._parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self._capture and self._stack and len(self._stack) == self._depth and tag == self._stack[-1]:
            text = _clean(" ".join(self._parts))
            if self._capture == "link" and self._a:
                self.links.append({**self._a, "text": text})
            elif self._capture == "paragraph" and text:
                self.paragraphs.append(text)
            elif self._capture == "summary" and text and not self.summary:
                self.summary = text
                self.paragraphs.append(text)
            elif self._capture == "heading" and text and not self.heading:
                self.heading = text
            self._capture = None
            self._a = None
            self._parts = []
        closing_level = len(self._stack)
        if self._stack and self._stack[-1] == tag:
            self._stack.pop()
        if tag == "div" and self._article_level == closing_level:
            self._article_level = None

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        return


def parse_board_page(source: str, board_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], set[int]]:
    parsed = _Cards()
    parsed.feed(source)
    rows = []
    for card in parsed.cards:
        source_url = urljoin(board_url, card["url"])
        if urlparse(source_url).hostname != urlparse(board_url).hostname:
            continue
        # Detail URLs are unique, public, and stable across reads.
        doc_id = source_url.rsplit("/", 1)[-1].removesuffix(".html")
        category = ""
        # The heading inside each card is the publication category; the card
        # paragraph is the source-provided short description.
        raw_start = source.find(card["url"])
        if raw_start >= 0:
            block_start = source.rfind('<div class="noticia', 0, raw_start)
            block_end = source.find("</div>", raw_start)
            block = source[block_start:block_end + 6] if block_start >= 0 and block_end >= 0 else ""
            match = re.search(r"<h3[^>]*>\s*<a[^>]*>\s*(.*?)\s*</a>", block, re.S | re.I)
            if match:
                category = _clean(re.sub(r"<[^>]+>", " ", match.group(1)))
        rows.append({
            "id": "valdodubra-board-" + hashlib.sha256(doc_id.encode("utf-8")).hexdigest()[:20],
            "fuente": "valdodubra_sede",
            "url": source_url,
            "titulo": card["title"],
            "fecha_publicacion": card.get("fecha_publicacion"),
            "fecha_fuente": card.get("fecha_fuente"),
            "categoria": category or None,
            "descripcion": card.get("descripcion"),
        })
    return rows, parsed.pages


def _archive_total(page: str) -> int | None:
    match = re.search(r"<b>\s*(\d+)\s*</b>\s*resultados atopados", page, re.I)
    return int(match.group(1)) if match else None


def _year_from_iso(value: str) -> int:
    return int(value[-4:])


class ValDoDubraAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.valdodubra.gal")

    @staticmethod
    def _fetch(url: str, data: bytes | None = None) -> str:
        headers = {"User-Agent": USER_AGENT}
        if data is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        req = Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
        with urlopen(req, timeout=_TIMEOUT) as response:
            body = response.read(4_000_001)
            if len(body) > 4_000_000:
                raise ValueError(f"Oversized public page: {url}")
            return body.decode(response.headers.get_content_charset() or "utf-8", "replace")

    @staticmethod
    def parse_notice_detail(source: str, notice: dict[str, Any], page_url: str) -> dict[str, Any]:
        parsed = _Detail()
        parsed.feed(source)
        text = " ".join(parsed.paragraphs)
        expediente = re.search(r"\bEXP(?:EDIENTE)?\s*:\s*([A-Z0-9./_-]+)", text, re.I)
        attachments = []
        for link in parsed.links:
            target = urljoin(page_url, link["href"])
            path = urlparse(target).path.lower()
            if "/downloads/tablon/" in path:
                attachments.append({"nombre": link["text"] or link["title"] or target.rsplit("/", 1)[-1], "url": target})
        result = dict(notice)
        if parsed.heading:
            source_heading = result.get("titulo")
            if source_heading and source_heading.casefold() == parsed.heading.casefold():
                # Current board entries use a compact category label as both
                # card heading and detail h2. Legacy news entries use a sentence
                # as their heading; keep those as titles, not invented categories.
                is_category = len(source_heading) <= 45 and not source_heading.rstrip().endswith((".", "!", "?"))
                result["categoria"] = source_heading if is_category else None
                result["titulo"] = parsed.summary if is_category and parsed.summary else parsed.heading
            else:
                result["categoria"] = source_heading or None
                result["titulo"] = parsed.heading
        procedure = re.search(r"\b(?:PROCEDEMENTO|PROCEDIMIENTO)\s*:\s*([^.;]+)", text, re.I)
        if procedure:
            result["procedimiento"] = procedure.group(1).strip()
        if expediente:
            result["expediente"] = expediente.group(1).rstrip(".,;")
        if text:
            result["descripcion"] = text
        if attachments:
            result["adjuntos"] = attachments
        return result

    def _get_page(self, url: str) -> str:
        page = self._fetch(url)
        if "Concello de Val do Dubra" not in page and "Concello de Val do Dubra" not in html.unescape(page):
            raise ValueError(f"Unexpected municipal board response: {url}")
        return page

    def _archive_search(self, start: date, end: date) -> tuple[list[dict[str, Any]], bool]:
        data = urlencode({
            "search": "search", "query": "",
            "startDate": start.strftime("%d/%m/%Y"),
            "endDate": end.strftime("%d/%m/%Y"),
        }).encode("ascii")
        page = self._fetch(BOARD_URL, data)
        rows, _ = parse_board_page(page)
        total = _archive_total(page)
        if total is None:
            raise ValueError("Board archive search did not return a result count")
        if total <= len(rows):
            return rows, False
        # The site reports the full count but may cap visible results. Split by
        # calendar year until all records in every interval are exposed.
        if start.year >= end.year:
            return rows, True
        mid = date((start.year + end.year) // 2, 7, 1)
        left, gap1 = self._archive_search(start, date.fromordinal(mid.toordinal() - 1))
        right, gap2 = self._archive_search(mid, end)
        merged = {row["id"]: row for row in left + right}
        return list(merged.values()), gap1 or gap2

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != urlparse(BOARD_URL).hostname:
            raise ValueError(f"Unexpected notice board host: {board_url}")
        first = self._get_page(board_url)
        pages = parse_board_page(first)[1]
        page_numbers = sorted(pages)
        if not page_numbers:
            raise ValueError("Municipal board has no verifiable pagination controls")
        by_id: dict[str, dict[str, Any]] = {}
        truncated = False
        clicks = 0
        for number in page_numbers:
            if number == 1:
                content = first
            else:
                url = board_url + ("&" if "?" in board_url else "?") + urlencode({"page": number})
                content = self._get_page(url)
                clicks += 1
            rows, _ = parse_board_page(content)
            if not rows:
                truncated = True
            for row in rows:
                by_id.setdefault(row["id"], row)
        # The e-sede archive is a public date-range search with a source count.
        # Use an unrestricted (blank query) interval, never subject keywords.
        archive_rows, archive_gap = self._archive_search(date(1900, 1, 1), date.today())
        truncated |= archive_gap
        for row in archive_rows:
            by_id.setdefault(row["id"], row)
        completed: list[dict[str, Any]] = []
        for index, row in enumerate(by_id.values()):
            detail_url = row["url"]
            try:
                detail = self._get_page(detail_url)
                completed.append(self.parse_notice_detail(detail, row, detail_url))
            except Exception:
                # Preserve the board listing even if a document detail page is
                # temporarily unavailable, and explicitly mark incomplete.
                completed.append(row)
                truncated = True
            if index < len(by_id) - 1:
                time.sleep(0.03)
        return BoardResult(board_url=BOARD_URL, anuncios=completed, clicks=clicks, truncated=truncated)

    @staticmethod
    def parse_planning(source: str) -> list[dict[str, Any]]:
        # SIOTUGA publishes an official static table and a dedicated inventory
        # link for each municipality. Keep the current general-plan record.
        row_match = re.search(r"(<tr>\s*<td>15088</td>\s*<td>Val do Dubra</td>.*?</tr>)", source, re.I | re.S)
        if not row_match:
            raise ValueError("SIOTUGA no longer exposes the verified Val do Dubra record")
        row_html = row_match.group(1)
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row_html, re.I | re.S)
        if len(cells) < 7:
            raise ValueError("SIOTUGA Val do Dubra record is incomplete")
        approval = _clean(re.sub(r"<[^>]+>", " ", cells[3]))
        inventory = re.search(r"href=['\"]([^'\"]*inventario\.php\?inv=1(?:&amp;|&)idconcello=15088)['\"]", row_html, re.I)
        if not inventory:
            raise ValueError("SIOTUGA plan inventory link is missing")
        inventory_url = urljoin(PLANNING_URL, html.unescape(inventory.group(1)))
        return [{
            "id": "valdodubra-proy-siotuga-15088-current-plan",
            "municipio": "Val do Dubra", "codigo_ine": "15088",
            "titulo": "Normas subsidiarias de planeamento de Val do Dubra",
            "tipo": "Normas subsidiarias de planeamento",
            "fase": _clean(re.sub(r"<[^>]+>", " ", cells[4])), "fecha": None,
            "fecha_aprob": approval,
            "fecha_publicacion": None,
            "url": PLANNING_URL, "url_documento": inventory_url,
            "source": "xunta_siotuga", "origen": "planeamiento_general_vigente",
            "descripcion": "SIOTUGA identifica estas Normas subsidiarias como o planeamento xeral vixente; o inventario público está enlazado desde o rexistro municipal.",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "O rexistro ofrece WMS, pero non se verificou unha xeometría descargable para este rexistro.",
        }]

    def backfill_proyectos(self, out_jsonl):
        import json
        from pathlib import Path
        from urllib.parse import urlparse
        page = self._fetch(PLANNING_URL)
        rows = self.parse_planning(page)
        path = Path(out_jsonl); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        from pathlib import Path
        path = Path(out_jsonl); path.parent.mkdir(parents=True, exist_ok=True); path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
