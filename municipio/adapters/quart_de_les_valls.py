"""Read the Sedipualb@ public notice board and its expired-notice archive."""
from __future__ import annotations

import html
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, build_opener, HTTPCookieProcessor
from http.cookiejar import CookieJar

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://quartdelesvalls.sede.dival.es/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
_D_M_Y = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_ROW = re.compile(r"<tbody\b[^>]*>\s*<tr\b.*?</tr>\s*</tbody>", re.I | re.S)


def _plain(fragment: str) -> str:
    class Text(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.values: list[str] = []
        def handle_data(self, data: str) -> None:
            self.values.append(data)
    parser = Text()
    parser.feed(fragment)
    return " ".join("".join(parser.values).split())


def _iso(value: str) -> str | None:
    match = _D_M_Y.search(value)
    if not match:
        return None
    try:
        day, month, year = (int(x) for x in match.groups())
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_listing(page: str, listing_url: str = BOARD) -> tuple[list[dict[str, Any]], list[int]]:
    """Parse one official list page and return records and available page indexes."""
    records: list[dict[str, Any]] = []
    for row in _ROW.findall(page):
        link = re.search(r'<a\b[^>]*href=["\']([^"\']*anuncio\.aspx\?id=(\d+)[^"\']*)["\'][^>]*>(.*?)</a>', row, re.I | re.S)
        if not link:
            continue
        title = _plain(link.group(3))
        if not title:
            alt = re.search(r'\balt=["\']([^"\']+)', link.group(3), re.I)
            title = html.unescape(alt.group(1)).strip() if alt else ""
        cells = re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.I | re.S)
        dates = _D_M_Y.findall(_plain(cells[1])) if len(cells) > 1 else []
        rec: dict[str, Any] = {
            "id": "sedipualba-46101-" + link.group(2),
            "fuente": "sedipualba-46101",
            "documento_id": link.group(2),
            "url": urljoin(listing_url, html.unescape(link.group(1))),
            "titulo": title,
        }
        if dates:
            date_strings = ["/".join(item) for item in dates]
            rec["fecha_publicacion"] = _iso(date_strings[0])
            if len(date_strings) > 1:
                rec["fecha_fin"] = _iso(date_strings[1])
        records.append(rec)
    options = re.findall(r'<option\b[^>]*value=["\'](\d+)["\'][^>]*>\s*P(?:&#225;|á)gina\s+\d+\s+de\s+\d+\s*</option>', page, re.I)
    return records, [int(value) for value in options]


def parse_detail(page: str, record: dict[str, Any]) -> dict[str, Any]:
    """Add the publication code, description and all exposed attachment URLs."""
    result = dict(record)
    code = re.search(r"Código de anuncio:\s*(\d+)", _plain(page), re.I)
    if code:
        result["codigo_anuncio"] = code.group(1)
    desc = re.search(r'<div\b[^>]*id=["\']ctl00_ctl00_cphM_cph_divDescripcion["\'][^>]*>(.*?)</div>', page, re.I | re.S)
    if desc:
        result["descripcion"] = _plain(desc.group(1)) or None
    files = []
    for match in re.finditer(r'<a\b(?=[^>]*class=["\'][^"\']*adjunto-descargar[^"\']*["\'])[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', page, re.I | re.S):
        href, anchor = match.groups()
        block_start = page.rfind("<div", 0, match.start())
        block = page[block_start:match.end()]
        name = re.search(r'class=["\']adjunto-titulo["\'][^>]*>(.*?)</', block, re.I | re.S)
        files.append({"titulo": _plain(name.group(1)) if name else _plain(anchor), "url": urljoin(result["url"], html.unescape(href))})
    if files:
        result["adjuntos"] = files
    return result


def _hidden_fields(page: str) -> dict[str, str]:
    fields = {}
    for match in re.finditer(r'<input\b(?=[^>]*type=["\']hidden["\'])[^>]*>', page, re.I):
        tag = match.group(0)
        name = re.search(r'\bname=["\']([^"\']+)', tag, re.I)
        value = re.search(r'\bvalue=["\']([^"\']*)', tag, re.I)
        if name:
            fields[name.group(1)] = html.unescape(value.group(1)) if value else ""
    return fields


def _next_page(page: str, page_index: int) -> dict[str, str]:
    fields = _hidden_fields(page)
    fields["__EVENTTARGET"] = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
    fields["__EVENTARGUMENT"] = ""
    fields["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"] = str(page_index)
    return fields


class QuartDeLesVallsAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipality's own Sedipualb@ seat."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://quartdelesvalls.sede.dival.es")

    @staticmethod
    def _fetcher() -> Callable[[Request], str]:
        opener = build_opener(HTTPCookieProcessor(CookieJar()))
        def fetch(request: Request) -> str:
            with opener.open(request, timeout=40) as response:
                raw = response.read(5_000_001)
                if len(raw) > 5_000_000:
                    raise ValueError("Sedipualb@ response exceeds 5 MB")
                return raw.decode(response.headers.get_content_charset() or "utf-8", "replace")
        return fetch

    def read_anuncios(self, board_url: str) -> BoardResult:
        fetch = self.config.get("fetch") or self._fetcher()
        lists: list[tuple[str, str]] = [(board_url, "active")]
        # Sedipualb@ links this public listing as the archive/certificate view.
        archive_url = board_url + ("&" if "?" in board_url else "?") + "pub=false"
        if archive_url != board_url:
            lists.append((archive_url, "archive"))
        records: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False
        details_visited: set[str] = set()
        for list_url, _kind in lists:
            request = Request(list_url, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
            page = fetch(request)
            rows, indexes = parse_listing(page, list_url)
            if not rows and "Anuncios publicados" not in _plain(page):
                raise ValueError(f"La respuesta no parece el tablón público: {list_url}")
            pages_visited += 1
            for row in rows:
                records.setdefault(row["id"], row)
            # The first page may expose a selector with all page indexes. Fetch each
            # remaining archive page using the ASP.NET form state and same session.
            for page_index in indexes[1:]:
                try:
                    data = urlencode(_next_page(page, page_index)).encode()
                    next_request = Request(list_url, data=data, headers={"User-Agent": "homes-municipio-anuncios/1.0", "Content-Type": "application/x-www-form-urlencoded", "Referer": list_url})
                    next_html = fetch(next_request)
                    next_rows, _ = parse_listing(next_html, list_url)
                    if not next_rows:
                        truncated = True
                        break
                    pages_visited += 1
                    page = next_html
                    for row in next_rows:
                        records.setdefault(row["id"], row)
                except Exception:
                    truncated = True
                    break
        # Read each official notice sheet for attachment URLs and document details.
        for rec in list(records.values()):
            try:
                details_visited.add(rec["url"])
                detail = fetch(Request(rec["url"], headers={"User-Agent": "homes-municipio-anuncios/1.0"}))
                records[rec["id"]] = parse_detail(detail, rec)
            except Exception:
                truncated = True
        if not records:
            raise ValueError(f"No se pudieron verificar anuncios públicos en {board_url}")
        self.config["_capture_pages_visited"] = pages_visited + len(details_visited)
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, pages_visited - 2), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "disabled", "rows": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])
    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])
    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
