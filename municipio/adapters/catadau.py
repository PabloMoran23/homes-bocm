"""Read Catadau's public Sedipualba notice board."""

from __future__ import annotations

import hashlib
import http.cookiejar
import html
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from html.parser import HTMLParser
from typing import Any, Callable
from urllib.parse import urlencode, urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult
from municipio.http import fetch_text


BOARD = "https://catadau.sede.dival.es/tablondeanuncios/"
RSS = "https://catadau.sede.dival.es/tablondeanuncios/tablon_rss.aspx"
USER_AGENT = "homes-municipio-catadau/1.0"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_CODE = re.compile(r"Código de anuncio:\s*(\d+)", re.I)


def _iso(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


class _ListParser(HTMLParser):
    """Extract announcement rows and explicit next-page links."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, str]] = []
        self.next_links: list[str] = []
        self.archive_page_values: list[str] = []
        self._in_page_select = False
        self._row_depth = 0
        self._cell_depth = 0
        self._cell_text = ""
        self._cells: list[str] = []
        self._row_link = ""
        self._row_title = ""
        self._row_date = ""
        self._in_span = False
        self._span_text = ""
        self._link_href = ""
        self._link_text = ""
        self._link_next = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        if tag == "tr" and "clickable" in (attr.get("class") or ""):
            self._row_depth = 1
            self._cells = []
            self._row_link = self._row_title = self._row_date = ""
        elif tag == "tr" and self._row_depth:
            self._row_depth += 1
        if self._row_depth and tag == "td":
            self._cell_depth = 1
            self._cell_text = ""
        elif self._cell_depth and tag in ("td", "span"):
            self._cell_depth += 1
        if self._row_depth and tag == "a" and attr.get("href", "").find("anuncio.aspx?id=") >= 0:
            self._row_link = attr["href"] or ""
            self._row_title = attr.get("title", "") or ""
        if tag == "a":
            text = (attr.get("title") or "").lower()
            classes = (attr.get("class") or "").lower()
            self._link_href = attr.get("href", "") or ""
            self._link_text = ""
            self._link_next = "next" in text or "siguiente" in text or "siguiente" in classes
        if tag == "select" and (attr.get("id") or "").endswith("ddlPaginaAnuncios"):
            self._in_page_select = True
        if tag == "option" and self._in_page_select and attr.get("value") is not None:
            self.archive_page_values.append(attr["value"] or "")
        if tag == "span" and self._row_depth:
            self._in_span = True
            self._span_text = ""

    def handle_data(self, data: str) -> None:
        if self._cell_depth:
            self._cell_text += data
        if self._in_span:
            self._span_text += data
        if self._link_href:
            self._link_text += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "select" and self._in_page_select:
            self._in_page_select = False
        if tag == "span" and self._in_span:
            self._in_span = False
            value = _clean(self._span_text)
            if _DATE.search(value) and " - " in value:
                self._row_date = value
        if tag == "td" and self._cell_depth:
            self._cells.append(_clean(self._cell_text))
            self._cell_depth = 0
        if tag == "a" and self._link_href:
            if self._link_next and self._link_href:
                self.next_links.append(self._link_href)
            self._link_href = ""
            self._link_text = ""
            self._link_next = False
        if tag == "tr" and self._row_depth:
            if self._row_link:
                title = self._cells[-1] if self._cells else self._row_title
                # The dated span is authoritative; fallback preserves the date cell.
                rowdate = self._row_date or next((c for c in self._cells if _DATE.search(c)), "")
                self.rows.append({"url": self._row_link, "titulo": _clean(title), "rango": _clean(rowdate)})
            self._row_depth -= 1


class _DetailParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.code = ""
        self.attachment_links: list[dict[str, str]] = []
        self._in_h2 = False
        self._h2 = ""
        self._in_attachment_title = False
        self._attachment_title = ""
        self._current_attachment_url = ""
        self._current_download_url = ""
        self._current_attachment_name = ""
        self._text = ""
        self._seal_text = ""
        self._in_content = False
        self._content_depth = 0
        self._p_depth = 0
        self._paragraph = ""
        self.description = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        ident = a.get("id", "") or ""
        classes = a.get("class", "") or ""
        if tag == "h2":
            self._in_h2 = True
            self._h2 = ""
        if ident == "contenido":
            self._in_content = True
            self._content_depth = 1
        elif self._in_content and tag == "div":
            self._content_depth += 1
        if self._in_content and tag == "p":
            self._p_depth = 1
            self._paragraph = ""
        elif self._p_depth and tag == "p":
            self._p_depth += 1
        if "adjunto-titulo" in classes:
            self._in_attachment_title = True
            self._attachment_title = ""
        if "adjunto" in classes and a.get("data-clickable-url"):
            self._current_attachment_url = a["data-clickable-url"] or ""
        if tag == "a" and "adjunto-descargar" in classes and a.get("href"):
            self._current_download_url = a["href"] or ""
        if ident.endswith("lblCodigo"):
            self._text = "code"
        if ident.endswith("lblFechaHoraSello"):
            self._text = "seal"

    def handle_data(self, data: str) -> None:
        if self._in_h2:
            self._h2 += data
        if self._in_attachment_title:
            self._attachment_title += data
        if self._p_depth:
            self._paragraph += data
        if self._text == "code":
            match = _CODE.search(data)
            if match:
                self.code = match.group(1)
        elif self._text == "seal":
            self._seal_text += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "h2" and self._in_h2:
            self.title = _clean(self._h2)
            self._in_h2 = False
        if tag == "div" and self._in_attachment_title:
            self._current_attachment_name = _clean(self._attachment_title)
            self._in_attachment_title = False
        if tag == "a" and self._current_download_url:
            self.attachment_links.append({
                "titulo": self._current_attachment_name,
                "url": self._current_download_url,
                "vista_url": self._current_attachment_url,
            })
            self._current_download_url = ""
        if tag == "p" and self._p_depth:
            self._p_depth -= 1
            if self._p_depth == 0:
                desc = _clean(self._paragraph)
                if desc:
                    self.description = (self.description + " " + desc).strip()
        if tag == "div" and self._in_content:
            self._content_depth -= 1
            if self._content_depth <= 0:
                self._in_content = False
        if tag == "span" and self._text in ("code", "seal"):
            self._text = ""


def _list_records(page: str, page_url: str) -> tuple[list[dict[str, str]], list[str]]:
    parser = _ListParser()
    parser.feed(page)
    records = []
    for row in parser.rows:
        item_url = urljoin(page_url, html.unescape(row["url"]))
        dates = list(_DATE.finditer(row["rango"]))
        records.append({
            "url": item_url,
            "titulo": row["titulo"],
            "fecha_publicacion": _iso(dates[0].group(0)) if dates else "",
            "fecha_fin": _iso(dates[1].group(0)) if len(dates) > 1 else "",
        })
    return records, parser.next_links


def _rss_records(payload: str) -> list[dict[str, str]]:
    # Sedipualba emits ISO-8859-1 while some servers claim UTF-8.
    try:
        root = ET.fromstring(payload)
    except ET.ParseError:
        root = ET.fromstring(payload.encode("latin-1", "replace"))
    out = []
    for item in root.findall(".//item"):
        title = _clean(item.findtext("title") or "")
        link = _clean(item.findtext("link") or "")
        pubdate = _clean(item.findtext("pubDate") or "")
        parsed_date = ""
        try:
            parsed_date = datetime.strptime(pubdate[:16], "%a, %d %b %Y").date().isoformat()
        except ValueError:
            pass
        if title and link:
            out.append({"url": link, "titulo": title, "fecha_publicacion": parsed_date, "fecha_fin": ""})
    return out


def _detail_fields(page: str) -> dict[str, Any]:
    parser = _DetailParser()
    parser.feed(page)
    code = parser.code
    seal = _clean(parser._seal_text)
    seal_date = _iso(seal)
    clock = re.search(r"\b(\d{1,2}:\d{2})\b", seal)
    return {
        "titulo": parser.title,
        "codigo_anuncio": code or None,
        "fecha_sello": seal_date,
        "fecha_hora_sello": f"{seal_date}T{clock.group(1)}" if seal_date and clock else None,
        "descripcion": parser.description or None,
        "adjuntos": parser.attachment_links,
    }


class CatadauAyuntamientoAdapter(AyuntamientoAdapter):
    """Sedipualba exposes the live board, its RSS mirror and individual notices."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.last_capture: dict[str, Any] = {}
        self._opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )

    def _fetch(self, url: str) -> str:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        encoding = "iso-8859-1" if "tablon_rss.aspx" in url else None
        return fetch_text(req, encoding=encoding, opener=self._opener.open, timeout=45)

    def _post_archive_page(self, url: str, page: str, page_value: str) -> str:
        hidden: dict[str, str] = {}
        for tag in re.findall(r"<input\b[^>]*>", page, re.I):
            if not re.search(r"\btype=[\"']hidden[\"']", tag, re.I):
                continue
            name = re.search(r"\bname=[\"']([^\"']+)[\"']", tag, re.I)
            value = re.search(r"\bvalue=[\"']([^\"']*)[\"']", tag, re.I)
            if name:
                hidden[html.unescape(name.group(1))] = html.unescape(value.group(1)) if value else ""
        hidden.update({
            "__EVENTTARGET": "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios",
            "__EVENTARGUMENT": "",
            "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios": page_value,
        })
        form = re.search(r"<form\b[^>]*>", page, re.I)
        action = re.search(r"\baction=[\"']([^\"']*)", form.group(0), re.I) if form else None
        target_url = urljoin(url, html.unescape(action.group(1))) if action else url
        request = urllib.request.Request(
            target_url,
            data=urlencode(hidden).encode("utf-8"),
            headers={
                "User-Agent": USER_AGENT,
                "Content-Type": "application/x-www-form-urlencoded",
                "Referer": url,
            },
            method="POST",
        )
        return fetch_text(request, opener=self._opener.open, timeout=45)

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[str], str] | None = None,
        max_pages: int = 100,
        delay_s: float = 0.1,
        sleep: Callable[[float], None] = time.sleep,
    ) -> BoardResult:
        get = fetch or self._fetch
        listing = urljoin(board_url, "./")
        pages: list[str] = []
        seen_pages: set[str] = set()
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        pagination_clicks = 0
        visited: list[str] = []
        page_url = listing
        while page_url:
            if page_url in seen_pages or len(pages) >= max_pages:
                truncated = True
                break
            seen_pages.add(page_url)
            visited.append(page_url)
            page = get(page_url)
            pages.append(page)
            rows, next_links = _list_records(page, page_url)
            if not rows and "pnlAnuncios" not in page and "no se han encontrado" not in page.lower():
                raise RuntimeError(f"El tablón no contiene una lista reconocible: {page_url}")
            for row in rows:
                records.setdefault(row["url"], dict(row, fuente_url=row["url"]))
            # Only follow explicit next-page links; a non-empty final page proves completion.
            nxt = next((urljoin(page_url, href) for href in next_links if urljoin(page_url, href) not in seen_pages), None)
            if not nxt:
                break
            page_url = nxt
            pagination_clicks += 1
            sleep(delay_s)

        # The public archive is a separate list and uses an ASP.NET dropdown
        # to expose its 30-row pages. Its values are all present in page one.
        archive_url = urljoin(board_url, "default.aspx?pub=false")
        try:
            archive_page = get(archive_url)
            visited.append(archive_url)
            archive_parser = _ListParser()
            archive_parser.feed(archive_page)
            if not archive_parser.rows and "pnlAnuncios" not in archive_page:
                raise RuntimeError(f"El archivo no contiene una lista reconocible: {archive_url}")
            archive_rows, _ = _list_records(archive_page, archive_url)
            for row in archive_rows:
                row["url_listado"] = archive_url
                row["fuente_url"] = row["url"]
                records.setdefault(row["url"], row)
            for page_value in archive_parser.archive_page_values[1:]:
                if len(pages) >= max_pages:
                    truncated = True
                    break
                if fetch is None:
                    archive_page = self._post_archive_page(archive_url, archive_page, page_value)
                    visited.append(archive_url + f"#page-{page_value}")
                else:
                    # Deterministic transport hook used by unit tests.
                    archive_page_url = f"{archive_url}&__archive_page={page_value}"
                    archive_page = get(archive_page_url)
                    visited.append(archive_page_url)
                pagination_clicks += 1
                pages.append(archive_page)
                archive_parser = _ListParser()
                archive_parser.feed(archive_page)
                if not archive_parser.rows:
                    truncated = True
                    break
                archive_rows, _ = _list_records(archive_page, archive_url)
                for row in archive_rows:
                    row["url_listado"] = archive_url
                    row["fuente_url"] = row["url"]
                    records.setdefault(row["url"], row)
        except Exception:
            truncated = True

        try:
            rss_page = get(RSS)
            visited.append(RSS)
            for item in _rss_records(rss_page):
                if item["url"] in records:
                    current = records[item["url"]]
                    current["fecha_publicacion"] = current.get("fecha_publicacion") or item["fecha_publicacion"]
                    current["titulo"] = current.get("titulo") or item["titulo"]
                else:
                    records[item["url"]] = dict(item, fuente_url=RSS)
        except Exception:
            truncated = True

        detail_pages: dict[str, str] = {}
        for item in list(records.values()):
            document_match = re.search(r"(?:^|&)id=([^&]+)", urlparse(item["url"]).query)
            identity = html.unescape(document_match.group(1)) if document_match else urlparse(item["url"]).query
            item["id"] = "catadau-sedipualba-" + hashlib.sha256(f"{urlparse(item['url']).netloc}|{identity}".encode()).hexdigest()[:24]
            item["fuente"] = "sedipualba_catadau"
            item["sede"] = "catadau.sede.dival.es"
            try:
                detail = get(item["url"])
            except Exception:
                truncated = True
                continue
            detail_pages[item["url"]] = detail
            visited.append(item["url"])
            fields = _detail_fields(detail)
            if fields.get("titulo"):
                item["titulo"] = fields["titulo"]
            item.update({k: v for k, v in fields.items() if k != "titulo"})
        list_page_count = sum(1 for url in visited if "anuncio.aspx?id=" not in url and url != RSS)
        self.last_capture = {"pages": visited, "listing_pages": list_page_count, "rss_url": RSS, "listing_count": len(records)}
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=pagination_clicks, truncated=truncated)

    # Project/licence capture is disabled in this manifest; satisfy the common
    # adapter contract without creating unrelated output.
    def backfill_licencias(self, out_jsonl):
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl, state_path):
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl):
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl, state_path):
        return {"status": "disabled", "rows": 0}
