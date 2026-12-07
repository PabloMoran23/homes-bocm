"""Public Sedipualba notice board and publication archive for Manuel."""
from __future__ import annotations

import hashlib
import html
import re
import time
import urllib.request
from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
from typing import Any, Callable
from urllib.parse import urlencode, urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://manuel.sede.dival.es/tablondeanuncios/default.aspx"
RSS = "https://manuel.sede.dival.es/tablondeanuncios/tablon_rss.aspx"
ARCHIVE = BOARD + "?pub=false"
HOST = "manuel.sede.dival.es"
UA = "homes-municipio-manuel-anuncios/1.0"
_DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_ID = re.compile(r"[?&]id=(\d+)")


def _iso(value: str) -> str | None:
    match = _DATE.search(value)
    if not match:
        return None
    try:
        return date(*(int(x) for x in (match.group(3), match.group(2), match.group(1)))).isoformat()
    except ValueError:
        return None


class _BoardParser(HTMLParser):
    """Extract public list rows, category options, and page selector state."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, Any]] = []
        self.options: list[tuple[str, str, bool]] = []
        self.hidden: dict[str, str] = {}
        self._row = False
        self._cell = False
        self._cell_text = ""
        self._cells: list[str] = []
        self._link = ""
        self._option: tuple[str, bool] | None = None
        self._option_text = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "input" and a.get("type", "").lower() == "hidden" and a.get("name"):
            self.hidden[a["name"]] = a.get("value") or ""
        if tag == "option":
            self._option = (a.get("value") or "", "selected" in a)
            self._option_text = ""
        if tag == "tr" and ("repAnuncios" in (a.get("id") or "") or "clickable" in (a.get("class") or "")):
            self._row, self._cells, self._link = True, [], ""
        if self._row and tag == "a":
            href = a.get("href") or ""
            if "/tablondeanuncios/anuncio.aspx" in href:
                self._link = href
        if self._row and tag in ("td", "span", "div"):
            if tag == "td" or a.get("class", "").startswith("anuncio-") or "lblFecha" in (a.get("id") or ""):
                self._cell, self._cell_text = True, ""

    def handle_data(self, data: str) -> None:
        if self._cell:
            self._cell_text += data
        if self._option is not None:
            self._option_text += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "option" and self._option is not None:
            value, selected = self._option
            self.options.append((value, self._option_text.strip(), selected))
            self._option = None
        if self._row and tag in ("td", "span", "div") and self._cell:
            value = " ".join(self._cell_text.split())
            if value:
                self._cells.append(value)
            self._cell = False
        if tag == "tr" and self._row:
            values = list(dict.fromkeys(self._cells))
            if self._link and values:
                title = values[-1]
                date_text = next((v for v in values if _DATE.search(v)), "")
                parts = []
                for day, month, year in _DATE.findall(date_text):
                    try:
                        parts.append(date(int(year), int(month), int(day)).isoformat())
                    except ValueError:
                        continue
                doc_id = _ID.search(self._link)
                if doc_id:
                    self.rows.append({"documento_id": doc_id.group(1), "titulo": html.unescape(title),
                                      "fecha_publicacion": parts[0] if parts else None,
                                      "fecha_fin": parts[1] if len(parts) > 1 else None,
                                      "url": self._link})
            self._row, self._cell = False, False


class _DetailParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.code = ""
        self.timestamp = ""
        self.attachments: list[dict[str, str]] = []
        self._capture = ""
        self._text = ""
        self._attachment = False
        self._attachment_depth = 0
        self._attachment_title = ""
        self._attachment_url = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "h2":
            self._capture, self._text = "title", ""
        elif tag == "span" and "lblCodigo" in (a.get("id") or ""):
            self._capture, self._text = "code", ""
        if tag == "div" and "adjunto" in (a.get("class") or "").split():
            self._attachment = True
            self._attachment_depth = 1
            self._attachment_title = ""
            self._attachment_url = a.get("data-clickable-url") or ""
        elif tag == "div" and self._attachment:
            self._attachment_depth += 1
        if self._attachment and tag == "a" and "adjunto-descargar" in (a.get("class") or ""):
            self._attachment_url = a.get("href") or self._attachment_url
        if tag == "span" and "lblFechaHoraSello" in (a.get("id") or ""):
            self._capture, self._text = "timestamp", ""
        if tag == "div" and "adjunto-titulo" in (a.get("class") or ""):
            self._capture, self._text = "attachment", ""

    def handle_data(self, data: str) -> None:
        if self._capture:
            self._text += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "h2" and self._capture == "title":
            self.title = " ".join(self._text.split())
            self._capture = ""
        elif tag == "span" and self._capture == "code":
            self.code = " ".join(self._text.split())
            self._capture = ""
        elif tag == "span" and self._capture == "timestamp":
            self.timestamp = " ".join(self._text.split())
            self._capture = ""
        elif tag == "div" and self._capture == "attachment":
            self._attachment_title = " ".join(self._text.split())
            self._capture = ""
        if tag == "div" and self._attachment:
            self._attachment_depth -= 1
            if self._attachment_depth <= 0:
                if self._attachment_title and self._attachment_url:
                    self.attachments.append({"titulo": self._attachment_title, "url": self._attachment_url})
                self._attachment = False


def _parse_rows(page: str, base: str) -> tuple[list[dict[str, Any]], list[tuple[str, str, bool]], dict[str, str]]:
    parser = _BoardParser()
    parser.feed(page)
    for row in parser.rows:
        row["url"] = urljoin(base, html.unescape(row["url"]))
    return parser.rows, parser.options, parser.hidden


def _rss_rows(payload: str) -> list[dict[str, Any]]:
    import xml.etree.ElementTree as ET
    root = ET.fromstring(payload)
    records = []
    for item in root.findall("./channel/item"):
        title = item.findtext("title") or ""
        url = item.findtext("link") or ""
        doc_id = _ID.search(url)
        pub = item.findtext("pubDate") or ""
        # RFC 822 date format is explicitly published by the municipal RSS.
        from email.utils import parsedate_to_datetime
        try:
            day = parsedate_to_datetime(pub).date().isoformat()
        except (TypeError, ValueError, OverflowError):
            day = None
        if doc_id and urlparse(url).hostname == HOST:
            records.append({"documento_id": doc_id.group(1), "titulo": title, "fecha_publicacion": day,
                            "fecha_fin": None, "url": url})
    return records


def _page_total(options: list[tuple[str, str, bool]]) -> int:
    pages = [int(value) for value, label, _ in options if re.search(r"P[aáà]gina\s+\d+\s+de\s+\d+", label, re.I)]
    return max(pages) + 1 if pages else 1


class ManuelAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://www.manuel.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_anuncios(board_url)

    def backfill_licencias(self, out_jsonl):
        return {"disabled": True, "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        return {"disabled": True, "rows": 0, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)


def read_anuncios(board_url: str, *, fetch: Callable[[urllib.request.Request], bytes] | None = None,
                  sleep: Callable[[float], None] = time.sleep, delay_s: float = 0.05) -> BoardResult:
    """Read current notices, RSS additions, and every public archive page."""
    if urlparse(board_url).hostname != HOST or not board_url.startswith("https://"):
        raise ValueError("Expected the official Manuel Sedipualba board URL")
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
    if fetch is None:
        def fetch(request: urllib.request.Request) -> bytes:
            with opener.open(request, timeout=45) as response:
                return response.read(4_000_000)

    visited = 0

    def get(url: str) -> str:
        nonlocal visited
        request = urllib.request.Request(url, headers={"User-Agent": UA})
        body = fetch(request)
        visited += 1
        try:
            return body.decode("utf-8-sig")
        except UnicodeDecodeError:
            return body.decode("iso-8859-1")

    records: dict[str, dict[str, Any]] = {}
    truncated = False
    current_page = get(board_url)
    current, _, _ = _parse_rows(current_page, board_url)
    if not current and "Listado de anuncios publicados" not in html.unescape(current_page):
        raise ValueError("The official current notice list was not recognized")
    for rec in current:
        records.setdefault(rec["documento_id"], rec)
    try:
        rss = _rss_rows(get(RSS))
        for rec in rss:
            records.setdefault(rec["documento_id"], rec)
    except Exception:
        truncated = True

    try:
        archive_page = get(ARCHIVE)
        archived, options, hidden = _parse_rows(archive_page, ARCHIVE)
        total = _page_total(options)
        for rec in archived:
            records.setdefault(rec["documento_id"], rec)
    except Exception:
        archived, options, hidden, total = [], [], {}, 0
        truncated = True
    archive_key = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
    if total > 1 and not options:
        truncated = True
    for page_index in range(1, total):
        sleep(delay_s)
        form = dict(hidden)
        form.update({"__EVENTTARGET": archive_key, "__EVENTARGUMENT": "", archive_key: str(page_index)})
        req = urllib.request.Request(ARCHIVE, data=urlencode(form).encode("ascii"), headers={
            "User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded", "Referer": ARCHIVE,
        })
        try:
            body = fetch(req)
            visited += 1
            try:
                page = body.decode("utf-8-sig")
            except UnicodeDecodeError:
                page = body.decode("iso-8859-1")
            page_rows, page_options, _ = _parse_rows(page, ARCHIVE)
            selected = next((int(v) for v, label, is_selected in page_options if is_selected and "P" in label), None)
            # A complete request must actually navigate to the requested page.
            if not page_rows or selected != page_index:
                truncated = True
                break
            for rec in page_rows:
                previous = records.get(rec["documento_id"])
                records[rec["documento_id"]] = {**(previous or {}), **rec}
            hidden = _parse_rows(page, ARCHIVE)[2]
        except Exception:
            truncated = True
            break

    # Enrich every unique notice from its own official detail page.
    for rec in list(records.values()):
        sleep(delay_s)
        try:
            page = get(rec["url"])
            detail = _DetailParser()
            detail.feed(page)
            if detail.title:
                rec["titulo"] = detail.title
            rec["codigo_anuncio"] = detail.code or rec["documento_id"]
            timestamp = re.search(r"(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2}:\d{2})", detail.timestamp)
            if timestamp:
                rec["fecha_hora_sello"] = f"{_iso(timestamp.group(1))}T{timestamp.group(2)}"
            rec["adjuntos"] = [{"titulo": a["titulo"], "url": urljoin(rec["url"], html.unescape(a["url"]))}
                               for a in detail.attachments]
            rec["categoria"] = None
            rec["descripcion"] = None
            rec["procedimiento"] = None
            rec["expediente"] = None
        except Exception:
            rec["adjuntos"] = []
            truncated = True
    result = []
    for rec in records.values():
        doc_id = rec["documento_id"]
        result.append({
            **rec,
            "id": "manuel-sedipualba-anuncio-" + hashlib.sha256(f"{HOST}|{doc_id}".encode()).hexdigest()[:20],
            "fuente": "sedipualba", "sede": HOST,
            "fecha_publicacion": rec.get("fecha_publicacion"), "fecha_fin": rec.get("fecha_fin"),
            "url": urljoin(BOARD, rec["url"]),
        })
    return BoardResult(board_url=board_url, anuncios=result, clicks=visited, truncated=truncated)
