"""Public SediPualba notice board for Valdeganga, including its archive."""
from __future__ import annotations

import html
import re
import time
import urllib.parse
import urllib.request
import http.cookiejar
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://valdeganga.sedipualba.es/tablondeanuncios/"
CURRENT_URL = BASE + "default.aspx"
ARCHIVE_URL = BASE + "default.aspx?pub=false"
RSS_URL = BASE + "tablon_rss.aspx"
USER_AGENT = "homes-municipio-valdeganga/1.0"
PAGE_SELECTOR = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
MAX_ARCHIVE_PAGES = 100


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


class _ListParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, Any]] = []
        self._row: dict[str, Any] | None = None
        self._field: str | None = None
        self._capture_title = False
        self._select: str | None = None
        self.page_values: list[str] = []
        self.page_label = ""
        self._capture_option = False
        self._option_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "select" and a.get("name") == PAGE_SELECTOR:
            self._select = PAGE_SELECTOR
        elif tag == "option" and self._select:
            self.page_values.append(a.get("value") or "")
            self._capture_option = True
            self._option_parts = []
        if tag == "tr" and "clickable" in (a.get("class") or ""):
            self._row = {"documentos": []}
        elif self._row is not None and tag == "a":
            href = a.get("href") or ""
            match = re.search(r"anuncio\.aspx\?id=(\d+)", href, re.I)
            if match:
                self._row["documento_id"] = match.group(1)
                self._row["url"] = urljoin(BASE, href)
        elif self._row is not None and tag == "span" and re.search(r"lblFecha$", a.get("id") or ""):
            self._field = "rango_fechas"
        elif self._row is not None and tag == "td" and self._row.get("rango_fechas"):
            self._capture_title = True

    def handle_data(self, data: str) -> None:
        if self._field == "rango_fechas" and self._row is not None:
            self._row["rango_fechas"] = self._row.get("rango_fechas", "") + data
        elif self._capture_title and self._row is not None:
            self._row["titulo"] = self._row.get("titulo", "") + data
        if self._capture_option:
            self._option_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "option" and self._capture_option:
            label = _clean("".join(self._option_parts))
            if label.startswith("Página "):
                self.page_label = label
            self._capture_option = False
        elif tag == "select" and self._select:
            self._select = None
        elif tag == "span" and self._field:
            self._field = None
        elif tag == "td" and self._capture_title:
            self._capture_title = False
        elif tag == "tr" and self._row is not None:
            row = self._row
            row["titulo"] = _clean(row.get("titulo", ""))
            raw_range = _clean(row.get("rango_fechas", ""))
            dates = [_iso(part) for part in re.findall(r"\d{1,2}/\d{1,2}/\d{4}", raw_range)]
            row["fecha_publicacion"] = next((d for d in dates if d), None)
            row["fecha_fin"] = dates[1] if len(dates) > 1 else None
            row.pop("rango_fechas", None)
            if row.get("documento_id") and row.get("titulo"):
                self.rows.append(row)
            self._row = None


class _DetailParser(HTMLParser):
    """Extract only fields shown in the public announcement detail page."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.parts: list[str] = []
        self.attachments: dict[str, dict[str, str]] = {}
        self._title = False
        self._in_text = False
        self._attachment_title = False
        self._current_attachment: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "h2":
            self._title = True
        if tag == "div" and "texto-anuncio" in (a.get("class") or ""):
            self._in_text = True
        if tag == "div" and "adjunto" in (a.get("class") or ""):
            href = a.get("data-clickable-url") or ""
            if href:
                self.attachments[href] = {"url": urljoin(BASE, href), "titulo": ""}
                self._current_attachment = href
        if tag == "div" and "adjunto-titulo" in (a.get("class") or ""):
            self._attachment_title = True
        if tag == "a":
            href = a.get("href") or ""
            if "documento.aspx?id=" in href:
                self.attachments.setdefault(href, {"url": urljoin(BASE, href), "titulo": ""})
                self._current_attachment = href

    def handle_data(self, data: str) -> None:
        if self._title:
            self.title += data
        if self._in_text:
            self.parts.append(data)
        if self._attachment_title and self._current_attachment in self.attachments:
            attachment = self.attachments[self._current_attachment]
            attachment["titulo"] = (attachment["titulo"] + " " + data).strip()

    def handle_endtag(self, tag: str) -> None:
        if tag == "h2":
            self._title = False
        elif tag == "div" and self._attachment_title:
            self._attachment_title = False
        elif tag == "div" and self._in_text:
            self._in_text = False


def parse_list_page(page: str) -> tuple[list[dict[str, Any]], int | None]:
    parser = _ListParser()
    parser.feed(page)
    total = None
    match = re.search(r"P[aá]gina\s+\d+\s+de\s+(\d+)", parser.page_label, re.I)
    if match:
        total = int(match.group(1))
    return parser.rows, total


def parse_detail(page: str) -> dict[str, Any]:
    parser = _DetailParser()
    parser.feed(page)
    title = _clean(parser.title)
    text = _clean(" ".join(parser.parts))
    for attachment in parser.attachments.values():
        if not attachment["titulo"]:
            attachment["titulo"] = title
    return {"titulo": title, "descripcion": text or None, "adjuntos": list(parser.attachments.values())}


def _hidden_fields(page: str) -> dict[str, str]:
    fields = {}
    for name, value in re.findall(
        r'<input\b[^>]*\bname="([^"]+)"[^>]*\bvalue="([^"]*)"[^>]*>', page, re.I
    ):
        if name.startswith("__") or "hf" in name:
            fields[name] = html.unescape(value)
    return fields


class ValdegangaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://valdeganga.sedipualba.es/")

    @staticmethod
    def _record(row: dict[str, Any]) -> dict[str, Any]:
        identifier = row["documento_id"]
        return {
            "id": f"sedipualba-valdeganga-{identifier}",
            "fuente": "sedipualba_valdeganga",
            "sede": "valdeganga.sedipualba.es",
            "documento_id": identifier,
            "url": row["url"],
            "titulo": row["titulo"],
            "fecha_publicacion": row.get("fecha_publicacion"),
            "fecha_fin": row.get("fecha_fin"),
            "adjuntos": row.get("adjuntos", []),
            **({"descripcion": row["descripcion"]} if row.get("descripcion") else {}),
        }

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[urllib.request.Request], str] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        delay_s: float = 0.05,
        max_pages: int = MAX_ARCHIVE_PAGES,
    ) -> BoardResult:
        opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        if fetch is None:
            def fetch(request: urllib.request.Request) -> str:
                with opener.open(request, timeout=40) as response:
                    return response.read().decode(response.headers.get_content_charset() or "utf-8", "replace")

        def get(url: str) -> str:
            return fetch(urllib.request.Request(url, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)}))

        truncated = False
        clicks = 0
        by_id: dict[str, dict[str, Any]] = {}

        # Current notices. RSS is an official exposed mirror of the same board;
        # retain its entries if its page changes shape, then merge by source ID.
        try:
            current_page = get(board_url if board_url.endswith("default.aspx") else CURRENT_URL)
            current_rows, _ = parse_list_page(current_page)
            for row in current_rows:
                by_id.setdefault(row["documento_id"], row)
            rss = get(RSS_URL)
            for item in re.finditer(r"<item>(.*?)</item>", rss, re.I | re.S):
                block = item.group(1)
                link = re.search(r"<link>\s*(.*?)\s*</link>", block, re.I | re.S)
                title = re.search(r"<title>\s*(.*?)\s*</title>", block, re.I | re.S)
                published = re.search(r"<pubDate>\s*(.*?)\s*</pubDate>", block, re.I | re.S)
                if not link:
                    continue
                href = html.unescape(link.group(1).strip())
                doc = re.search(r"[?&]id=(\d+)", href)
                if not doc:
                    continue
                row = {
                    "documento_id": doc.group(1), "url": href,
                    "titulo": _clean(title.group(1)) if title else "",
                    "fecha_publicacion": None, "fecha_fin": None, "adjuntos": [],
                }
                if published:
                    try:
                        from email.utils import parsedate_to_datetime
                        row["fecha_publicacion"] = parsedate_to_datetime(published.group(1)).date().isoformat()
                    except (TypeError, ValueError, OverflowError):
                        pass
                if row["titulo"]:
                    by_id.setdefault(row["documento_id"], row)
        except Exception:
            truncated = True

        # Published/expired archive, page selector is a WebForms postback.
        try:
            page = get(ARCHIVE_URL)
            rows, total_pages = parse_list_page(page)
            if not rows or total_pages is None:
                raise ValueError("El archivo no expone anuncios ni selector de páginas")
            for row in rows:
                by_id.setdefault(row["documento_id"], row)
            visited = {0}
            fields = _hidden_fields(page)
            for page_no in range(1, min(total_pages, max_pages)):
                sleep(delay_s)
                body = dict(fields)
                body.update({"__EVENTTARGET": PAGE_SELECTOR, "__EVENTARGUMENT": "", PAGE_SELECTOR: str(page_no)})
                request = urllib.request.Request(
                    ARCHIVE_URL,
                    data=urllib.parse.urlencode(body).encode("utf-8"),
                    headers={"User-Agent": self.config.get("user_agent", USER_AGENT),
                             "Content-Type": "application/x-www-form-urlencoded",
                             "Referer": ARCHIVE_URL},
                )
                response = fetch(request)
                clicks += 1
                next_rows, _ = parse_list_page(response)
                # The server must confirm a real page transition by exposing rows
                # with a different source identity than the first page.
                if not next_rows or all(r["documento_id"] in {x["documento_id"] for x in rows} for r in next_rows):
                    truncated = True
                    break
                rows = next_rows
                for row in rows:
                    by_id.setdefault(row["documento_id"], row)
                visited.add(page_no)
                fields = _hidden_fields(response)
            if len(visited) < total_pages:
                truncated = True
            if total_pages > max_pages:
                truncated = True
        except Exception:
            truncated = True

        # Follow official detail pages for descriptions and attachment URLs.
        # A failed detail is a coverage gap, not a reason to discard other rows.
        for row in by_id.values():
            try:
                sleep(delay_s)
                detail = parse_detail(get(row["url"]))
                if detail.get("titulo"):
                    row["titulo"] = detail["titulo"]
                if detail.get("descripcion"):
                    row["descripcion"] = detail["descripcion"]
                if detail.get("adjuntos"):
                    row["adjuntos"] = detail["adjuntos"]
            except Exception:
                truncated = True
        records = [self._record(row) for row in by_id.values()]
        return BoardResult(board_url=board_url, anuncios=records, clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
