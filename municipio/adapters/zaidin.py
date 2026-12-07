"""Public Sedipualba notice board for Zaidín (Huesca)."""
from __future__ import annotations

import hashlib
import html
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://zaidin.sedipualba.es/tablondeanuncios/"
RSS = "https://zaidin.sedipualba.es/tablondeanuncios/tablon_rss.aspx"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso(value: str | None) -> str | None:
    match = _DMY.fullmatch((value or "").strip())
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


class _ListParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, str]] = []
        self._row: dict[str, str] | None = None
        self._in_row = False
        self._capture = ""
        self._chunks: list[str] = []
        self.next_links: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "tr":
            self._row, self._in_row = {}, True
        if tag == "a":
            href = attrs.get("href", "")
            rel = attrs.get("rel", "").lower().split()
            title = attrs.get("title", "").lower()
            if "next" in rel or "siguiente" in title:
                self.next_links.append(href)
            if self._in_row and "anuncio.aspx?id=" in href:
                self._row["url"] = href
        if tag == "img" and self._in_row and attrs.get("alt"):
            self._row["titulo"] = attrs["alt"]
        if tag == "span" and self._in_row and "lblFecha" in attrs.get("id", ""):
            self._capture = "fecha"
            self._chunks = []

    def handle_data(self, data):
        if self._capture:
            self._chunks.append(data)

    def handle_endtag(self, tag):
        if tag == "span" and self._capture:
            if self._row is not None:
                self._row[self._capture] = " ".join("".join(self._chunks).split())
            self._capture, self._chunks = "", []
        if tag == "tr" and self._row is not None:
            if self._row.get("url"):
                self.rows.append(self._row)
            self._row, self._in_row = None, False


class _DetailParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.code = ""
        self.description_parts: list[str] = []
        self.attachments: list[dict[str, str]] = []
        self.exposure = ""
        self._capture = ""
        self._chunks: list[str] = []
        self._attachment: dict[str, str] | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "")
        ident = a.get("id", "")
        if tag == "h2":
            self._capture, self._chunks = "title", []
        elif tag == "span" and "lblCodigo" in ident:
            self._capture, self._chunks = "code", []
        elif "fechas-exposicion" in cls:
            self._capture, self._chunks = "exposure", []
        elif tag == "div" and "adjunto clickable" in cls:
            self._attachment = {}
            if a.get("data-clickable-url"):
                self._attachment["url"] = a["data-clickable-url"]
        elif self._attachment is not None and tag == "a" and "adjunto-descargar" in cls:
            self._attachment["download_url"] = a.get("href", "")
        elif self._attachment is not None and "adjunto-titulo" in cls:
            self._capture, self._chunks = "attachment_title", []
        elif tag == "p" and self._capture != "title":
            self._capture, self._chunks = "description", []

    def handle_data(self, data):
        if self._capture:
            self._chunks.append(data)

    def handle_endtag(self, tag):
        if tag in ("h2", "span", "div", "p") and self._capture:
            text = " ".join("".join(self._chunks).split())
            if self._capture == "title": self.title_parts.append(text)
            elif self._capture == "code": self.code = text
            elif self._capture == "description" and text: self.description_parts.append(text)
            elif self._capture == "exposure": self.exposure = text
            elif self._capture == "attachment_title" and self._attachment is not None:
                self._attachment["title"] = text
            self._capture, self._chunks = "", []
        if tag == "div" and self._attachment is not None:
            if self._attachment.get("title"):
                self.attachments.append(self._attachment)
            self._attachment = None


def parse_list_page(page: str, page_url: str = BOARD) -> tuple[list[dict[str, Any]], list[str]]:
    parser = _ListParser()
    parser.feed(page)
    rows = []
    for row in parser.rows:
        url = urljoin(page_url, html.unescape(row["url"]))
        title_match = re.search(r'<img[^>]+alt=["\']([^"\']+)', page)
        title = html.unescape(row.get("titulo", ""))
        if not title:
            continue
        dates = [x.strip() for x in row.get("fecha", "").split("-")]
        aid = re.search(r"[?&]id=(\d+)", url)
        rows.append({"url": url, "titulo": title,
                     "fecha_publicacion": _iso(dates[0] if dates else None),
                     "fecha_fin": _iso(dates[1] if len(dates) > 1 else None),
                     "documento_id": aid.group(1) if aid else None})
    return rows, [urljoin(page_url, html.unescape(x)) for x in parser.next_links]


def parse_rss(content: str) -> list[dict[str, Any]]:
    root = ET.fromstring(content)
    output = []
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        if not title or not url:
            continue
        published = item.findtext("pubDate")
        pub_date = None
        if published:
            from email.utils import parsedate_to_datetime
            try: pub_date = parsedate_to_datetime(published).date().isoformat()
            except (TypeError, ValueError, OverflowError): pass
        aid = re.search(r"[?&]id=(\d+)", url)
        output.append({"url": url, "titulo": title, "fecha_publicacion": pub_date,
                       "documento_id": aid.group(1) if aid else None})
    return output


def parse_detail(page: str, url: str) -> dict[str, Any]:
    parser = _DetailParser()
    parser.feed(page)
    data: dict[str, Any] = {}
    if parser.code:
        data["expediente"] = parser.code.replace("Código de anuncio:", "").strip()
    if parser.description_parts:
        data["descripcion"] = "\n".join(parser.description_parts)
    attachments = []
    for attachment in parser.attachments:
        attachments.append({k: urljoin(url, html.unescape(v)) if k.endswith("url") else v
                            for k, v in attachment.items() if v})
    if attachments:
        data["adjuntos"] = attachments
    return data


class ZaidinAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug="zaidin", config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://zaidin.sedipualba.es")

    def read_anuncios(self, board_url: str, *, fetch: Callable[[str], str] | None = None,
                      max_pages: int = 100) -> BoardResult:
        fetch = fetch or self._fetch
        seen_pages: set[str] = set()
        records: dict[str, dict[str, Any]] = {}
        queue = [board_url]
        truncated = False
        while queue:
            page_url = queue.pop(0)
            if page_url in seen_pages:
                truncated = True
                continue
            if len(seen_pages) >= max_pages:
                truncated = True
                break
            seen_pages.add(page_url)
            try:
                rows, next_urls = parse_list_page(fetch(page_url), page_url)
            except Exception:
                truncated = True
                continue
            if not rows:
                truncated = True
            for row in rows:
                records.setdefault(row["url"], row)
            queue.extend(u for u in next_urls if u not in seen_pages and u not in queue)
        try:
            rss = parse_rss(fetch(RSS))
            for row in rss:
                records.setdefault(row["url"], row)
        except Exception:
            truncated = True
        for url, rec in list(records.items()):
            try:
                detail = parse_detail(fetch(url), url)
                records[url] = {**rec, **detail}
            except Exception:
                truncated = True
        rows = []
        for rec in records.values():
            identity = rec.get("documento_id") or rec["url"]
            rows.append({"id": "zaidin-sedipualba-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
                         "fuente": "sedipualba", "sede": urlparse(rec["url"]).netloc,
                         "url": rec["url"], **rec})
        return BoardResult(board_url=board_url, anuncios=rows, clicks=max(0, len(seen_pages) - 1), truncated=truncated)

    def _fetch(self, url: str) -> str:
        req = urllib.request.Request(url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-zaidin/1.0")})
        with urllib.request.urlopen(req, timeout=30) as response:
            body = response.read(5_000_001)
            if len(body) > 5_000_000:
                raise ValueError("Zaidín response exceeds 5 MB")
            return body.decode(response.headers.get_content_charset() or "utf-8", "replace")

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}
    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable municipal planning feed verified"}
    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
