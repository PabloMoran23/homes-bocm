"""Public Sedipualba notice board and retired-notice archive for Higueruela."""
from __future__ import annotations

import html
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://higueruela.sedipualba.es/tablondeanuncios/default.aspx"
RSS = "https://higueruela.sedipualba.es/tablondeanuncios/tablon_rss.aspx"
ARCHIVE = BOARD + "?pub=false"
_TAG = re.compile(r"<[^>]+>")
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_ANNOUNCEMENT = re.compile(r"/tablondeanuncios/anuncio\.aspx\?id=(\d+)", re.I)


def _text(markup: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(_TAG.sub(" ", markup))).strip()


def _iso(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _attr(tag: str, name: str) -> str | None:
    match = re.search(rf"\b{re.escape(name)}\s*=\s*(['\"])(.*?)\1", tag, re.I | re.S)
    return html.unescape(match.group(2)) if match else None


def parse_board_page(page: str, source_url: str = BOARD) -> list[dict[str, Any]]:
    """Parse one Sedipualba list page without filtering its notices."""
    rows = []
    for block in re.findall(r"<tbody\b[^>]*>.*?</tbody>", page, re.I | re.S):
        link = re.search(r"<a\b[^>]*href\s*=\s*(['\"])(.*?)\1", block, re.I | re.S)
        if not link:
            continue
        href = html.unescape(link.group(2))
        match = _ANNOUNCEMENT.search(href)
        if not match:
            continue
        announcement_id = match.group(1)
        date_match = re.search(r"<span\b[^>]*lblFecha[^>]*>(.*?)</span>", block, re.I | re.S)
        interval = _text(date_match.group(1)) if date_match else ""
        # Extract the documented interval directly; the end date is not a
        # publication date and is kept separately.
        date_values = [date(int(y), int(m), int(d)).isoformat() for d, m, y in _DATE.findall(interval)
                       if _valid_date(d, m, y)]
        cells = re.findall(r"<td\b[^>]*>(.*?)</td>", block, re.I | re.S)
        title = _text(cells[-1]) if cells else _text(re.sub(r"<span\b[^>]*lblFecha[^>]*>.*?</span>", "", block, flags=re.I | re.S))
        if not title:
            continue
        detail_url = urllib.parse.urljoin(source_url, href)
        rows.append({
            "id": f"higueruela-sedipualba-{announcement_id}",
            "fuente": "sedipualba_higueruela",
            "documento_id": announcement_id,
            "url": detail_url,
            "url_tablero": BOARD,
            "titulo": title,
            "fecha_publicacion": date_values[0] if date_values else None,
            "fecha_fin": date_values[1] if len(date_values) > 1 else None,
            "periodo_exposicion": interval or None,
            "categoria": None,
            "procedimiento": None,
            "descripcion": None,
            "expediente": None,
            "adjuntos": [],
        })
    return rows


def _valid_date(day: str, month: str, year: str) -> bool:
    try:
        date(int(year), int(month), int(day))
        return True
    except ValueError:
        return False


def parse_detail(page: str, record: dict[str, Any], detail_url: str) -> dict[str, Any]:
    """Enrich a board row with its official detail text, time, and attachments."""
    title_match = re.search(r"<h2\b[^>]*>(.*?)</h2>", page, re.I | re.S)
    if title_match and _text(title_match.group(1)):
        record["titulo"] = _text(title_match.group(1))
    code = re.search(r"Código de anuncio:\s*(\d+)", html.unescape(page), re.I)
    if code:
        record["expediente"] = code.group(1)
    exposure = re.search(r"Expuesto\s+(?:actualmente|anteriormente)\s+desde\s+el\s+d[ií]a\s+(\d{1,2}/\d{1,2}/\d{4})(?:\s+al\s+(\d{1,2}/\d{1,2}/\d{4}))?", _text(page), re.I)
    if exposure:
        record["fecha_publicacion"] = _iso(exposure.group(1)) or record.get("fecha_publicacion")
        if exposure.group(2):
            record["fecha_fin"] = _iso(exposure.group(2)) or record.get("fecha_fin")
    paragraphs = re.findall(r"<p\b[^>]*>(.*?)</p>", page, re.I | re.S)
    description = " ".join(filter(None, (_text(p) for p in paragraphs)))
    if description:
        record["descripcion"] = description
    seal = re.search(r"lblFechaHoraSello[^>]*>(.*?)</span>", page, re.I | re.S)
    if seal:
        value = _text(seal.group(1))
        match = re.search(r"(\d{1,2}/\d{1,2}/\d{4})", value)
        if match:
            record["fecha_sello"] = _iso(match.group(1))
    attachments = []
    for block in re.findall(r"<div\b[^>]*class=['\"][^'\"]*\badjunto\b[^'\"]*['\"][^>]*>.*?</div>\s*</div>", page, re.I | re.S):
        download = re.search(r"<a\b[^>]*href\s*=\s*(['\"])(.*?)\1", block, re.I | re.S)
        title = re.search(r"class=['\"][^'\"]*adjunto-titulo[^'\"]*['\"][^>]*>(.*?)</div>", block, re.I | re.S)
        if download:
            attachments.append({"titulo": _text(title.group(1)) if title else None,
                                "url": urllib.parse.urljoin(detail_url, html.unescape(download.group(2)))})
    if not attachments:
        # The detail page uses nested wrappers that vary between Sedipualba versions.
        for href in re.findall(r"href\s*=\s*(['\"])(.*?documento\.aspx\?id=\d+[^'\"]*)\1", page, re.I | re.S):
            attachments.append({"titulo": None, "url": urllib.parse.urljoin(detail_url, html.unescape(href[1]))})
    record["adjuntos"] = list({item["url"]: item for item in attachments}.values())
    record["url"] = detail_url
    return record


class _FormParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hidden: dict[str, str] = {}
        self.pages: list[str] = []
        self.select_name: str | None = None
        self.in_page_select = False
        self.in_option = False
        self.option_value = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "input" and a.get("type", "").lower() == "hidden" and a.get("name"):
            self.hidden[a["name"]] = a.get("value") or ""
        elif tag == "select":
            self.select_name = a.get("name")
            self.in_page_select = bool(self.select_name and self.select_name.endswith("ddlPaginaAnuncios"))
        elif tag == "option" and self.in_page_select:
            self.in_option = True
            self.option_value = a.get("value") or ""

    def handle_data(self, data: str) -> None:
        if self.in_option and "P" in data and "gina" in data:
            self.pages.append(self.option_value)

    def handle_endtag(self, tag: str) -> None:
        if tag == "option":
            self.in_option = False
        elif tag == "select":
            self.in_page_select = False
            self.select_name = None


def _page_values(page: str) -> tuple[dict[str, str], list[str]]:
    parser = _FormParser()
    parser.feed(page)
    return parser.hidden, list(dict.fromkeys(parser.pages))


def _rss_rows(xml_data: bytes) -> list[dict[str, Any]]:
    root = ET.fromstring(xml_data)
    rows = []
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        match = _ANNOUNCEMENT.search(link)
        if not title or not match:
            continue
        published = item.findtext("pubDate")
        parsed_date = None
        if published:
            try:
                parsed_date = datetime.strptime(published.strip(), "%a, %d %b %Y %H:%M:%S %Z").date().isoformat()
            except ValueError:
                pass
        identity = match.group(1)
        rows.append({"id": f"higueruela-sedipualba-{identity}", "fuente": "sedipualba_higueruela",
                     "documento_id": identity, "url": link, "url_tablero": BOARD, "titulo": title,
                     "fecha_publicacion": parsed_date, "fecha_fin": None, "categoria": None,
                     "procedimiento": None, "descripcion": None, "expediente": None, "adjuntos": []})
    return rows


def _request(opener: Any, url: str, *, data: bytes | None = None, referer: str | None = None, timeout: int = 30) -> bytes:
    headers = {"User-Agent": "homes-municipio-higueruela/1.0"}
    if referer:
        headers["Referer"] = referer
    if data is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    request = urllib.request.Request(url, data=data, headers=headers)
    with opener.open(request, timeout=timeout) as response:
        body = response.read(2_000_001)
    if len(body) > 2_000_000:
        raise ValueError(f"Respuesta demasiado grande: {url}")
    return body


def _decode(data: bytes) -> str:
    # Sedipualba pages are UTF-8; RSS is explicitly ISO-8859-1.
    return data.decode("utf-8", "replace")


def _as_bytes(data: bytes | str) -> bytes:
    return data.encode("utf-8") if isinstance(data, str) else data


class HigueruelaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://higueruela.sedipualba.es")

    def read_anuncios(self, board_url: str, *, fetch: Callable[..., bytes] | None = None) -> BoardResult:
        """Union of current list, retired public archive, and official RSS.

        The archive exposes a server-rendered page selector. Every page is
        fetched with its ASP.NET view state; detail pages provide stable item
        codes, documented exposure dates and original attachment URLs.
        """
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
        fetch = fetch or (lambda url, **kw: _request(opener, url, **kw))
        records: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False

        def add_page_data(page_html: str, page_url: str) -> None:
            for record in parse_board_page(page_html, page_url):
                prior = records.get(record["id"])
                if prior:
                    for key, value in record.items():
                        if value not in (None, [], "") and prior.get(key) in (None, [], ""):
                            prior[key] = value
                else:
                    records[record["id"]] = record

        def crawl_list(url: str) -> None:
            nonlocal pages_visited, truncated
            try:
                first = _decode(fetch(url))
                pages_visited += 1
                first_rows = parse_board_page(first, url)
                add_page_data(first, url)
                hidden, page_values = _page_values(first)
                # The UI declares every page. An absent selector is valid only
                # when the response explicitly renders a no-results panel.
                empty = bool(re.search(r"sin anuncios|no hay anuncios|no se han encontrado", _text(first), re.I))
                if not page_values:
                    if not empty and not first_rows:
                        truncated = True
                    return
                select_name = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
                seen_page_signatures = {tuple(row["id"] for row in first_rows)}
                for value in page_values:
                    if value == "0":
                        continue
                    form = dict(hidden)
                    form.update({"__EVENTTARGET": select_name, "__EVENTARGUMENT": "", select_name: value})
                    body = urllib.parse.urlencode(form).encode("utf-8")
                    try:
                        response = _decode(fetch(url, data=body, referer=url))
                        pages_visited += 1
                        response_rows = parse_board_page(response, url)
                        signature = tuple(row["id"] for row in response_rows)
                        if not response_rows and not empty:
                            truncated = True
                            break
                        if signature and signature in seen_page_signatures:
                            truncated = True
                            break
                        seen_page_signatures.add(signature)
                        add_page_data(response, url)
                        new_hidden, _ = _page_values(response)
                        if new_hidden:
                            hidden = new_hidden
                    except (OSError, urllib.error.URLError, ValueError):
                        truncated = True
                        break
            except (OSError, urllib.error.URLError, ValueError, ET.ParseError):
                truncated = True

        crawl_list(board_url)
        crawl_list(ARCHIVE)
        try:
            rss_data = fetch(RSS)
            pages_visited += 1
            for record in _rss_rows(rss_data):
                records.setdefault(record["id"], record)
        except (OSError, urllib.error.URLError, ValueError, ET.ParseError):
            truncated = True

        # Every document reference is read publicly for source metadata and
        # attachments. A failed detail is retained in the union but marks it
        # incomplete because its exposed fields could not be collected.
        for record in records.values():
            detail_url = record["url"]
            try:
                page = _decode(fetch(detail_url, referer=BOARD))
                pages_visited += 1
                if "Código de anuncio" not in html.unescape(page):
                    truncated = True
                    continue
                parse_detail(page, record, detail_url)
            except (OSError, urllib.error.URLError, ValueError):
                truncated = True

        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=pages_visited, truncated=truncated)

    def _no_data(self, path: Path, reason: str) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._no_data(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._no_data(out_jsonl, "No verified planning feed separate from the general notice board")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
