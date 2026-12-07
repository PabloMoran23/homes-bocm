"""Read Casinos' public Sedipualba notice board and ended-notice archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://casinos.sede.dival.es/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
HOST = "casinos.sede.dival.es"
DEFAULT_HEADERS = {"User-Agent": "homes-municipio-casinos/1.0"}
_DATE = re.compile(r"(?P<day>\d{1,2})/(?P<month>\d{1,2})/(?P<year>\d{4})")
_ID = re.compile(r"[?&]id=(\d+)")
_PAGE_SELECTOR = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"


def _iso(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    try:
        return date(*(int(match.group(k)) for k in ("year", "month", "day"))).isoformat()
    except ValueError:
        return None


class _Page(HTMLParser):
    """Small deterministic parser for the ASP.NET listing and detail markup."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, str]] = []
        self.options: list[str] = []
        self.fields: dict[str, str] = {}
        self.attachments: list[dict[str, str]] = []
        self._row: dict[str, str] | None = None
        self._cell: list[str] | None = None
        self._cell_no = 0
        self._option: list[str] | None = None
        self._option_value = ""
        self._select_name = ""
        self._select_value = ""
        self._is_page_select = False
        self._paragraph: list[str] | None = None
        self._current_attachment: dict[str, str] | None = None
        self._text_target: tuple[str, list[str]] | None = None
        self._in_grid = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "table" and "gridview" in (a.get("class") or "").split():
            self._in_grid = True
        elif tag == "tr" and self._in_grid:
            self._row = {}
            self._cell_no = 0
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []
            self._cell_href = ""
        elif tag == "a" and self._row is not None and self._cell is not None:
            self._cell_href = urljoin(BOARD, a.get("href") or "")
            if self._cell_href and not self._row.get("url"):
                self._row["url"] = self._cell_href
        elif tag == "select":
            self._select_name = a.get("name") or ""
            self._select_value = ""
            self._is_page_select = self._select_name.endswith("ddlPaginaAnuncios") or self._select_name == "page"
        elif tag == "option":
            self._option_value = a.get("value") or ""
            self._option = []
            self._option_selected = "selected" in a
        elif tag == "input" and a.get("name"):
            kind = (a.get("type") or "").lower()
            if kind not in {"submit", "button", "image", "reset", "file"}:
                if kind not in {"checkbox", "radio"} or "checked" in a:
                    self.fields[a["name"]] = a.get("value") or ""
        elif tag == "p" and a.get("id") is None:
            self._paragraph = []
        elif tag == "div" and "adjunto" in (a.get("class") or "").split():
            self._current_attachment = {"url": a.get("data-clickable-url") or ""}
        elif tag == "div" and "adjunto-titulo" in (a.get("class") or "").split() and self._current_attachment is not None:
            self._text_target = ("attachment_title", [])
        elif tag == "a" and "adjunto-descargar" in (a.get("class") or "").split() and self._current_attachment is not None:
            self._current_attachment["download_url"] = a.get("href") or ""

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)
        if self._option is not None:
            self._option.append(data)
        if self._paragraph is not None:
            self._paragraph.append(data)
        if self._text_target:
            self._text_target[1].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._cell is not None and self._row is not None:
            value = " ".join("".join(self._cell).split())
            if self._cell_no == 1:
                self._row["dates"] = value
            elif self._cell_no == 2:
                self._row["title"] = value
            self._cell_no += 1
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row.get("url") and self._row.get("title"):
                self.rows.append(self._row)
            self._row = None
        elif tag == "table" and self._in_grid:
            self._in_grid = False
        elif tag == "option" and self._option is not None:
            if self._is_page_select:
                self.options.append(self._option_value)
            if getattr(self, "_option_selected", False):
                self._select_value = self._option_value
            self._option = None
        elif tag == "select":
            if self._select_name:
                self.fields[self._select_name] = self._select_value
            self._select_name = ""
            self._is_page_select = False
        elif tag == "p" and self._paragraph is not None:
            text = " ".join("".join(self._paragraph).split())
            if text:
                self.fields["descripcion"] = (self.fields.get("descripcion", "") + " " + text).strip()
            self._paragraph = None
        elif tag == "div" and self._text_target:
            if self._text_target[0] == "attachment_title" and self._current_attachment is not None:
                self._current_attachment["titulo"] = " ".join("".join(self._text_target[1]).split())
            self._text_target = None
        elif tag == "div" and self._current_attachment is not None:
            title = self._current_attachment.get("titulo")
            if title:
                self.attachments.append(self._current_attachment)
                self._current_attachment = None


def parse_listing(page: str) -> tuple[list[dict[str, Any]], list[str], dict[str, str]]:
    parsed = _Page()
    parsed.feed(page)
    rows = []
    for row in parsed.rows:
        pieces = [part.strip() for part in row.get("dates", "").split("-")]
        rows.append({
            "titulo": row["title"],
            "url": row["url"],
            "fecha_publicacion": _iso(pieces[0] if pieces else None),
            "fecha_fin": _iso(pieces[1] if len(pieces) > 1 else None),
            "categoria": "General",
        })
    return rows, parsed.options, parsed.fields


def parse_detail(page: str, announcement_url: str) -> dict[str, Any]:
    parsed = _Page()
    parsed.feed(page)
    text = " ".join(HTMLText(page).text.split())
    match = re.search(r"Codi d'anunci\s+(\d+)", text, re.I)
    exposure = re.search(r"Exposat actualment des del dia\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if exposure:
        parsed.fields["fecha_publicacion"] = _iso(exposure.group(1)) or ""
    if match:
        parsed.fields["codigo_anuncio"] = match.group(1)
    parsed.fields["adjuntos"] = parsed.attachments
    parsed.fields["url"] = announcement_url
    return parsed.fields


class HTMLText(HTMLParser):
    def __init__(self, value: str = "") -> None:
        super().__init__(convert_charrefs=True)
        self.text = ""
        self.feed(value)

    def handle_data(self, data: str) -> None:
        self.text += " " + data


def _postback_form(page: str, selected: str) -> dict[str, str]:
    parsed = _Page()
    parsed.feed(page)
    data = dict(parsed.fields)
    data[_PAGE_SELECTOR] = selected
    data["__EVENTTARGET"] = _PAGE_SELECTOR
    data["__EVENTARGUMENT"] = ""
    return data


class CasinosAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://casinos.sede.dival.es/")
        self.session = requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    def read_anuncios(self, board_url: str) -> BoardResult:
        sources = (board_url, urljoin(board_url, "?pub=false"))
        records: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        detail_failures = False
        truncated = False
        for source in sources:
            try:
                response = self.session.get(source, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != HOST:
                    raise ValueError("unexpected redirect away from official Casinos board")
            except requests.RequestException:
                truncated = True
                continue
            page = response.text
            listings, page_values, _ = parse_listing(page)
            if not page_values:
                raise ValueError(f"official listing did not expose a page selector: {source}")
            expected_pages = len(page_values)
            for page_index in range(expected_pages):
                if page_index:
                    try:
                        response = self.session.post(
                            source,
                            data=_postback_form(page, str(page_index)),
                            headers={"Referer": source},
                            timeout=30,
                        )
                        response.raise_for_status()
                        if urlparse(response.url).hostname != HOST:
                            raise ValueError("unexpected pagination redirect")
                        page = response.text
                        listings, actual_values, _ = parse_listing(page)
                        if (
                            page_index == expected_pages - 1
                            and not listings
                            and "no s'han trobat anuncis" in " ".join(HTMLText(page).text.lower().split())
                        ):
                            # The board advertises one extra terminal page in its retired archive.
                            # It explicitly confirms that this page has no notices.
                            pages_visited += 1
                            break
                        if len(actual_values) != expected_pages or str(page_index) not in actual_values:
                            truncated = True
                            break
                    except (requests.RequestException, ValueError):
                        truncated = True
                        break
                pages_visited += 1
                for listing in listings:
                    match = _ID.search(listing["url"])
                    if not match:
                        truncated = True
                        continue
                    notice_id = match.group(1)
                    identity = f"{HOST}|{notice_id}"
                    key = "casinos-sedipualba-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
                    rec: dict[str, Any] = {
                        "id": key, "fuente": "sedipualba", "sede": HOST,
                        "documento_id": notice_id, "url": listing["url"],
                        "titulo": listing["titulo"],
                        "fecha_publicacion": listing["fecha_publicacion"],
                        "fecha_fin": listing["fecha_fin"],
                        "categoria": listing["categoria"],
                        "procedimiento": None,
                        "descripcion": None,
                        "expediente": None,
                        "codigo_anuncio": notice_id,
                        "adjuntos": [],
                    }
                    records.setdefault(key, rec)
            # Details are retrieved once per union after both lists are collected.
        for rec in records.values():
            try:
                response = self.session.get(rec["url"], timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != HOST:
                    raise ValueError("unexpected detail redirect")
                detail = parse_detail(response.text, rec["url"])
                for field in ("fecha_publicacion", "fecha_fin", "descripcion", "expediente", "codigo_anuncio", "adjuntos"):
                    if detail.get(field) not in (None, "", []):
                        rec[field] = detail[field]
            except (requests.RequestException, ValueError):
                detail_failures = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=max(pages_visited - len(sources), 0),
            truncated=truncated or detail_failures,
        )

    # This municipality's project and licence outputs are explicitly disabled.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
