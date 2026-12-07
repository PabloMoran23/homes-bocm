"""Public notice board reader for Doneztebe / Santesteban (Sedipualba)."""
from __future__ import annotations

import hashlib
import html
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from html.parser import HTMLParser
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sedeelectronica.doneztebe.es/tablondeanuncios/"
ARCHIVE = BOARD + "default.aspx?pub=false"
RSS = BOARD + "tablon_rss.aspx"
HOST = "sedeelectronica.doneztebe.es"
USER_AGENT = "homes-municipio-doneztebe/1.0"
MAX_ARCHIVE_PAGES = 50


def _text(value: str) -> str:
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_listing(page: str) -> tuple[list[dict[str, Any]], dict[str, str], list[str]]:
    """Return page records, hidden WebForms fields and available page indexes."""
    fields = {
        html.unescape(name): html.unescape(value)
        for name, value in re.findall(
            r'<input\b(?=[^>]*\btype=["\']hidden["\'])(?=[^>]*\bname=["\']([^"\']+)["\'])(?=[^>]*\bvalue=["\']([^"\']*)["\'])[^>]*>',
            page,
            re.I,
        )
    }
    selector = re.search(
        r'<select\b[^>]*id=["\']ctl00_ctl00_cphM_cph_ddlPaginaAnuncios["\'][^>]*>(.*?)</select>',
        page,
        re.I | re.S,
    )
    page_indexes = re.findall(r'<option\b[^>]*value=["\'](\d+)["\']', selector.group(1), re.I) if selector else ["0"]
    rows: list[dict[str, Any]] = []
    for row in re.findall(r'<tr\b[^>]*>.*?</tr>', page, re.I | re.S):
        link = re.search(r'href=["\']([^"\']*anuncio\.aspx\?id=(\d+)[^"\']*)["\']', row, re.I)
        if not link:
            continue
        notice_url = urljoin(BOARD, html.unescape(link.group(1)))
        if urlparse(notice_url).scheme != "https" or urlparse(notice_url).hostname != HOST:
            continue
        cells = re.findall(r'<td\b[^>]*>(.*?)</td>', row, re.I | re.S)
        if len(cells) < 3:
            continue
        date_text = _text(cells[1])
        dates = re.findall(r'\d{1,2}/\d{1,2}/\d{4}', date_text)
        title = _text(cells[2])
        if not title:
            continue
        rows.append({
            "documento_id": link.group(2),
            "url": notice_url,
            "titulo": title,
            "fecha_publicacion": _iso(dates[0]) if dates else None,
            "fecha_fin": _iso(dates[1]) if len(dates) > 1 else None,
        })
    return rows, fields, page_indexes


def parse_detail(page: str, record: dict[str, Any]) -> dict[str, Any]:
    content = page
    heading = re.search(r'<h2\b[^>]*>(.*?)</h2>', content, re.I | re.S)
    if heading:
        record["titulo"] = _text(heading.group(1))
    code = re.search(r'Código de anuncio:\s*(\d+)', _text(content), re.I)
    if code:
        record["codigo_anuncio"] = code.group(1)
    exposure = re.search(
        r'Expuesto\s+(?:anteriormente\s+)?desde\s+el\s+d[ií]a\s+(\d{1,2}/\d{1,2}/\d{4})\s+al\s+(\d{1,2}/\d{1,2}/\d{4})',
        _text(content),
        re.I,
    )
    if exposure:
        record["fecha_publicacion"] = _iso(exposure.group(1))
        record["fecha_fin"] = _iso(exposure.group(2))
    desc = re.search(r'<div\b[^>]*style=["\'][^"\']*padding:\s*10px[^"\']*["\'][^>]*>(.*?)</div>', content, re.I | re.S)
    if desc:
        description = _text(desc.group(1))
        if description:
            record["descripcion"] = description
    attachments = []
    for link in re.finditer(r'<a\b[^>]*>', content, re.I | re.S):
        if not re.search(r'\bclass=["\'][^"\']*adjunto-descargar', link.group(0), re.I):
            continue
        href = re.search(r'\bhref=["\']([^"\']+)', link.group(0), re.I)
        if not href:
            continue
        prior = content[:link.start()]
        titles = list(re.finditer(r'<div\b[^>]*class=["\'][^"\']*adjunto-titulo[^"\']*["\'][^>]*>(.*?)</div>', prior, re.I | re.S))
        title = titles[-1] if titles else None
        url = urljoin(BOARD, html.unescape(href.group(1)))
        if url and urlparse(url).hostname == HOST:
            attachments.append({"titulo": _text(title.group(1)) if title else "", "url": url})
    if attachments:
        record["adjuntos"] = attachments
    return record


def parse_rss(feed: str) -> list[dict[str, Any]]:
    root = ET.fromstring(feed)
    records = []
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        parsed = urlparse(url)
        match = re.search(r"[?&]id=(\d+)", parsed.query)
        if title and match and parsed.scheme == "https" and parsed.hostname == HOST:
            pub_date = item.findtext("pubDate") or ""
            try:
                from email.utils import parsedate_to_datetime
                published = parsedate_to_datetime(pub_date).date().isoformat()
            except (TypeError, ValueError, OverflowError):
                published = None
            records.append({"documento_id": match.group(1), "url": url, "titulo": title,
                            "fecha_publicacion": published, "fecha_fin": None})
    return records


class DoneztebeAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config or {}, base_url or "https://www.doneztebe.eus")

    @staticmethod
    def _default_fetch(request: urllib.request.Request) -> str:
        with urllib.request.urlopen(request, timeout=35) as response:
            raw = response.read(5_000_001)
            if len(raw) > 5_000_000:
                raise ValueError("Doneztebe response exceeded 5 MB")
            charset = response.headers.get_content_charset() or "utf-8"
            return raw.decode(charset, "replace")

    def read_anuncios(
        self, board_url: str, *, fetch: Callable[[urllib.request.Request], str] | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> BoardResult:
        if urlparse(board_url).hostname != HOST:
            raise ValueError("Unexpected Doneztebe board host")
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
        request_fetch = fetch
        if request_fetch is None:
            def request_fetch(request: urllib.request.Request) -> str:
                with opener.open(request, timeout=35) as response:
                    raw = response.read(5_000_001)
                    if len(raw) > 5_000_000:
                        raise ValueError("Doneztebe response exceeded 5 MB")
                    return raw.decode(response.headers.get_content_charset() or "utf-8", "replace")
        def get(url: str) -> str:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            return request_fetch(req)

        truncated = False
        by_id: dict[str, dict[str, Any]] = {}
        try:
            current_page = get(BOARD)
            current_rows, _, _ = parse_listing(current_page)
            if not current_rows:
                raise ValueError("The published board did not expose a recognized notice list")
            for record in current_rows:
                by_id[record["documento_id"]] = record
        except Exception:
            raise

        try:
            page = get(ARCHIVE)
            archive_rows, hidden, page_indexes = parse_listing(page)
            if not archive_rows:
                raise ValueError("The archive did not expose a recognized notice list")
            if len(page_indexes) > MAX_ARCHIVE_PAGES:
                page_indexes = page_indexes[:MAX_ARCHIVE_PAGES]
                truncated = True
            for record in archive_rows:
                by_id.setdefault(record["documento_id"], record)
            visited: set[str] = {"0"}
            for index in page_indexes[1:]:
                if index in visited:
                    truncated = True
                    break
                visited.add(index)
                sleep(0.1)
                fields = dict(hidden)
                fields.update({
                    "__EVENTTARGET": "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios",
                    "__EVENTARGUMENT": "",
                    "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios": index,
                })
                request = urllib.request.Request(
                    ARCHIVE, data=urllib.parse.urlencode(fields).encode("utf-8"),
                    headers={"User-Agent": USER_AGENT, "Referer": ARCHIVE,
                             "Content-Type": "application/x-www-form-urlencoded"},
                )
                page = request_fetch(request)
                rows, new_hidden, _ = parse_listing(page)
                if not rows or not any(r["documento_id"] not in by_id for r in rows):
                    truncated = True
                    break
                for record in rows:
                    by_id.setdefault(record["documento_id"], record)
                hidden = new_hidden
        except Exception:
            truncated = True

        try:
            for record in parse_rss(get(RSS)):
                by_id.setdefault(record["documento_id"], record)
        except Exception:
            truncated = True

        for record in list(by_id.values()):
            try:
                detail = get(record["url"])
                parse_detail(detail, record)
            except Exception:
                truncated = True
            identity = f"{HOST}|{record['documento_id']}"
            record["id"] = "doneztebe-sedipualba-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
            record["fuente"] = "sedipualba"
            record["sede"] = HOST
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, len(visited) - 1) if 'visited' in locals() else 0,
                           truncated=truncated)

    def backfill_proyectos(self, out_jsonl):
        raise RuntimeError("No reliable municipal planning feed verified for Doneztebe")

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        from pathlib import Path
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
