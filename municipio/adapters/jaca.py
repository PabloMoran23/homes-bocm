"""Public notice-board reader for Jaca's Sedipualba electronic seat."""
from __future__ import annotations

import hashlib
import html
import http.cookiejar
import json
import re
import xml.etree.ElementTree as ET
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import HTTPCookieProcessor, Request, build_opener

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://jaca.sedipualba.es/tablondeanuncios/default.aspx"
ACTIVE = BOARD
ARCHIVE = BOARD + "?pub=false"
RSS = "https://jaca.sedipualba.es/tablondeanuncios/tablon_rss.aspx"
PLANNING_INDEX = "https://www.jaca.es/ayuntamiento/plan-general-de-ordenacion-urbana.html"
USER_AGENT = "homes-municipio-anuncios-jaca/1.0"
_DATE_RANGE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})\s*-\s*(\d{1,2})/(\d{1,2})/(\d{4})")
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_AREAS = {"1291": "Recursos humanos", "1289": "Secretaría", "1292": "Tesorería", "1293": "Urbanismo"}


def _iso(day: str, month: str, year: str) -> str | None:
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


class _ListingParser(HTMLParser):
    """Extract board row IDs/titles/dates and any explicit next-page links."""
    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.rows: list[dict[str, Any]] = []
        self.pages: list[str] = []
        self._tbody = False
        self._tr = False
        self._in_td = False
        self._cell = ""
        self._cells: list[str] = []
        self._href = ""
        self._row_link = ""
        self._anchor_depth = 0
        self._anchor_text = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "tbody":
            self._tbody = True
        elif tag == "tr" and self._tbody:
            self._tr, self._cells, self._row_link = True, [], ""
        elif tag == "td" and self._tr:
            self._in_td, self._cell = True, ""
        elif tag == "a":
            self._anchor_depth += 1
            self._anchor_text = ""
            href = a.get("href") or ""
            rel = (a.get("rel") or "").lower()
            title = (a.get("title") or "").lower()
            aria = (a.get("aria-label") or "").lower()
            self._href = href
            if href and ("next" in rel or "siguiente" in title or "siguiente" in aria):
                self.pages.append(urljoin(self.base_url, href))
            if href and "anuncio.aspx?id=" in href.lower():
                self._row_link = urljoin(self.base_url, href)
        elif self._in_td and tag == "img" and a.get("alt"):
            self._cell += " " + a["alt"]

    def handle_data(self, data: str) -> None:
        if self._in_td:
            self._cell += data
        if self._anchor_depth:
            self._anchor_text += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._anchor_depth:
            self._anchor_depth -= 1
            label = " ".join(self._anchor_text.split()).lower()
            if label in {"siguiente", "next", "›", "»"} and self._href:
                self.pages.append(urljoin(self.base_url, self._href))
        elif tag == "td" and self._in_td:
            self._cells.append(" ".join(html.unescape(self._cell).split()))
            self._in_td = False
        elif tag == "tr" and self._tr:
            if self._row_link and len(self._cells) >= 2:
                title = self._cells[-1].strip()
                # First non-empty cell usually carries the exposure period.
                period = next((c for c in self._cells if _DATE.search(c)), "")
                start = end = None
                m = _DATE_RANGE.search(period)
                if m:
                    start, end = _iso(*m.groups()[:3]), _iso(*m.groups()[3:])
                else:
                    m = _DATE.search(period)
                    if m:
                        start = _iso(*m.groups())
                if title:
                    aid = re.search(r"[?&]id=(\d+)", self._row_link)
                    self.rows.append({
                        "documento_id": aid.group(1) if aid else None,
                        "titulo": title,
                        "fecha_publicacion": start,
                        "fecha_fin": end,
                        "url": self._row_link,
                    })
            self._tr = False
        elif tag == "tbody":
            self._tbody = False


class _DetailParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.code = ""
        self.description_parts: list[str] = []
        self.attachments: list[dict[str, str]] = []
        self.in_h2 = False
        self.in_desc = False
        self.in_attachment_title = False
        self.in_code = False
        self._text = ""
        self._attachment: dict[str, str] | None = None
        self._attach_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if tag == "h2":
            self.in_h2, self._text = True, ""
        if tag == "span" and (a.get("id") or "").endswith("lblCodigo"):
            self.in_code, self._text = True, ""
        if tag == "div" and "adjunto" in classes:
            self._attachment = {"url": a.get("data-clickable-url", ""), "titulo": ""}
            self._attach_depth = 1
        elif self._attachment and tag == "div":
            self._attach_depth += 1
        if self._attachment and tag == "a" and "adjunto-descargar" in (a.get("class") or ""):
            self._attachment["url"] = a.get("href", self._attachment.get("url", ""))
        if self._attachment and tag == "div" and "adjunto-titulo" in classes:
            self.in_attachment_title, self._text = True, ""
        if tag == "div" and "fechas-exposicion" in classes:
            self.in_desc = False
        # Main notice body is the first paragraph after #leer; retain visible text.
        if tag == "p" and self.title and not self.attachments:
            self.in_desc, self._text = True, ""

    def handle_data(self, data: str) -> None:
        if self.in_h2 or self.in_code or self.in_attachment_title or self.in_desc:
            self._text += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "h2" and self.in_h2:
            self.title, self.in_h2 = " ".join(self._text.split()), False
        elif tag == "span" and self.in_code:
            m = re.search(r"(\d+)", self._text)
            self.code, self.in_code = (m.group(1) if m else ""), False
        elif tag == "div" and self._attachment:
            if self.in_attachment_title:
                self._attachment["titulo"] = " ".join(self._text.split())
                self.in_attachment_title = False
            self._attach_depth -= 1
            if self._attach_depth <= 0:
                self.attachments.append(self._attachment)
                self._attachment = None
        elif tag == "p" and self.in_desc:
            text = " ".join(self._text.split())
            if text:
                self.description_parts.append(text)
            self.in_desc = False


def parse_listing(source_html: str, source_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    parser = _ListingParser(source_url)
    parser.feed(source_html)
    return parser.rows, list(dict.fromkeys(parser.pages))


def parse_detail(source_html: str) -> dict[str, Any]:
    parser = _DetailParser()
    parser.feed(source_html)
    code = parser.code
    exposure = re.search(r"Expuesto actualmente desde el d[ií]a\s+(\d{1,2}/\d{1,2}/\d{4})", source_html, re.I)
    publication = None
    if exposure:
        m = _DATE.fullmatch(exposure.group(1))
        publication = _iso(*m.groups()) if m else None
    attachments = []
    for item in parser.attachments:
        item["url"] = html.unescape(item.get("url", ""))
        if item["url"]:
            attachments.append(item)
    return {
        "codigo_anuncio": code or None,
        "titulo": parser.title or None,
        "descripcion": "\n".join(parser.description_parts) or None,
        "fecha_publicacion": publication,
        "adjuntos": attachments,
    }


def _hidden_fields(source_html: str) -> dict[str, str]:
    fields = {}
    for match in re.finditer(r"<input\b([^>]*)>", source_html, re.I):
        attrs = dict(re.findall(r"([\w:-]+)=['\"]([^'\"]*)['\"]", match.group(1)))
        if attrs.get("type", "").lower() == "hidden" and attrs.get("name"):
            fields[html.unescape(attrs["name"])] = html.unescape(attrs.get("value", ""))
    return fields


class JacaAyuntamientoAdapter(AyuntamientoAdapter):
    """Read current and archived announcements from Jaca's official seat."""
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.jaca.es")
        self._opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def _fetch(self, url: str) -> str:
        req = Request(url, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with self._opener.open(req, timeout=30) as response:
            payload = response.read(2_000_001)
            if len(payload) > 2_000_000:
                raise ValueError(f"Jaca source exceeds bounded response size: {url}")
            return payload.decode(response.headers.get_content_charset() or "utf-8", "replace")

    def _save_evidence(self, url: str, body: str) -> None:
        directory = self.config.get("evidence_dir")
        if not directory:
            return
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        key = hashlib.sha256(url.encode()).hexdigest()[:16]
        suffix = ".xml" if url.endswith(".aspx") and "rss" in url.lower() else ".html"
        (path / f"jaca-{key}{suffix}").write_text(body, encoding="utf-8")

    def _area_category_map(self, active_pages: list[tuple[str, str]], active_ids: set[str]) -> dict[str, str]:
        """Use the official area filters to retain categories for current rows."""
        categories: dict[str, str] = {}
        for page_url, source_html in active_pages:
            fields = _hidden_fields(source_html)
            if not fields:
                continue
            for area_id, label in _AREAS.items():
                form = {**fields, "ctl00$ctl00$cphM$cph$ddlArea": area_id,
                        "ctl00$ctl00$cphM$cph$btnBuscar": "Buscar"}
                req = Request(page_url, data=urlencode(form).encode("utf-8"), headers={
                    "User-Agent": self.config.get("user_agent", USER_AGENT),
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Referer": page_url,
                })
                try:
                    with self._opener.open(req, timeout=30) as response:
                        payload = response.read(2_000_001)
                        if len(payload) > 2_000_000:
                            raise ValueError("filtered Jaca listing exceeds bounded response size")
                        body = payload.decode(response.headers.get_content_charset() or "utf-8", "replace")
                    self._save_evidence(f"{page_url}#area={area_id}", body)
                except Exception:
                    continue
                filtered, _ = parse_listing(body, page_url)
                ids = {row["documento_id"] for row in filtered if row.get("documento_id")}
                # Ignore an unfiltered response: it cannot establish a category.
                if ids and ids.issubset(active_ids):
                    for doc_id in ids:
                        categories.setdefault(doc_id, label)
        return categories

    def read_anuncios(self, board_url: str, *, fetch: Callable[[str], str] | None = None) -> BoardResult:
        get_page = fetch or self._fetch
        notices: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        listing_pages = 0
        truncated = False
        active_page_bodies: list[tuple[str, str]] = []
        # Both endpoints are official parts of the municipal board: current list
        # and its separately exposed public history/archive.
        for root in (board_url, ARCHIVE):
            queue = [root]
            while queue:
                page_url = queue.pop(0)
                if page_url in visited:
                    continue
                if listing_pages >= 100:
                    truncated = True
                    break
                visited.add(page_url)
                try:
                    body = get_page(page_url)
                    self._save_evidence(page_url, body)
                except Exception:
                    truncated = True
                    continue
                listing_pages += 1
                if root == board_url:
                    active_page_bodies.append((page_url, body))
                rows, next_pages = parse_listing(body, page_url)
                # A non-empty official table or explicit empty-state is required
                # to regard a response as a complete listing page.
                if not rows and "Anuncios publicados" not in body and "Hist&#243;rico de anuncios" not in body:
                    truncated = True
                queue.extend(url for url in next_pages if url not in visited)
                for row in rows:
                    key = row.get("documento_id") or row["url"]
                    notices.setdefault(key, row)
        active_ids = {row.get("documento_id") for row in notices.values() if row.get("documento_id")}
        area_categories = self._area_category_map(active_page_bodies, active_ids) if fetch is None else {}
        # The board advertises RSS as a public mirror of current announcements.
        # Preserve its evidence and use it to recover rows if HTML and RSS differ.
        try:
            feed = get_page(RSS)
            self._save_evidence(RSS, feed)
            root = ET.fromstring(feed)
            for item in root.findall("./channel/item"):
                link = item.findtext("link") or ""
                match = re.search(r"[?&]id=(\d+)", link)
                if not match:
                    continue
                key = match.group(1)
                notices.setdefault(key, {
                    "documento_id": key,
                    "titulo": item.findtext("title") or "",
                    "fecha_publicacion": None,
                    "fecha_fin": None,
                    "url": link,
                })
        except Exception:
            truncated = True
        for key, row in list(notices.items()):
            try:
                body = get_page(row["url"])
                self._save_evidence(row["url"], body)
                detail = parse_detail(body)
                if not detail["titulo"]:
                    truncated = True
                row.update({k: v for k, v in detail.items() if v not in (None, [], "")})
                row["titulo"] = detail.get("titulo") or row["titulo"]
                row["fecha_publicacion"] = detail.get("fecha_publicacion") or row.get("fecha_publicacion")
                row["fuente_url"] = row["url"]
                row["categoria"] = area_categories.get(row.get("documento_id"))
                row["procedimiento"] = None
                row["expediente"] = None
                row["id"] = "jaca-sedipualba-" + hashlib.sha256(f"22130|{key}".encode()).hexdigest()[:20]
            except Exception:
                truncated = True
                row["fuente_url"] = row["url"]
                row["id"] = "jaca-sedipualba-" + hashlib.sha256(f"22130|{key}".encode()).hexdigest()[:20]
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=max(0, listing_pages - 2), truncated=truncated)

    # Jaca's official PGOU index is a document/reference archive, not a feed of
    # current development projects with reliable project records or geometry.
    # The manifest disables project ingestion; these methods only satisfy the
    # common adapter contract if invoked directly.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "PGOU document archive is not a verified project feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
