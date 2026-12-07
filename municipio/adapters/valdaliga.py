"""Public reader for Valdáliga's SimplificaCloud electronic notice board."""
from __future__ import annotations

import hashlib
import html
import re
import ssl
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from html.parser import HTMLParser
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENTRY_URL = "https://sedevaldaliga.simplificacloud.com/ABSIS/EAD/WebsPublicacion/eMiservicio/castellano/eMiservicio/41E6BF9D755E4825AF8E6B49E85B5079.asp"
USER_AGENT = "homes-municipio-valdaliga-anuncios/1.0"


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", value))).strip()


def _iso(value: str) -> str | None:
    value = value.strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


class _Page(HTMLParser):
    """Extract table rows, links and form labels without assuming a category."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, str]] = []
        self.links: list[tuple[str, str, str]] = []
        self.cells: list[tuple[str, str]] = []
        self.cell_tag: str | None = None
        self.cell_text: list[str] = []
        self.current_row: dict[str, str] | None = None
        self.link_href = ""
        self.link_text: list[str] = []
        self.in_link = False
        self.row_attrs: dict[str, str | None] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if tag == "tr": self.current_row = {}; self.row_attrs = a
        if tag in ("td", "th"):
            self.cell_tag = tag; self.cell_text = []
        if tag == "a":
            self.in_link = True; self.link_href = a.get("href") or ""; self.link_text = []
            self.links.append((self.link_href, "", a.get("rel") or ""))

    def handle_data(self, data: str) -> None:
        if self.cell_tag: self.cell_text.append(data)
        if self.in_link: self.link_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self.cell_tag:
            self.cells.append((self.cell_tag, " ".join("".join(self.cell_text).split())))
            self.cell_tag = None
        if tag == "tr" and self.current_row is not None:
            vals = [v for t, v in self.cells if t == "td"]
            if vals and any(vals):
                self.rows.append({"_cells": "\n".join(vals), "_onclick": self.row_attrs.get("onclick") or ""})
            self.cells = []; self.current_row = None
        if tag == "a" and self.in_link:
            href = self.link_href
            text = " ".join("".join(self.link_text).split())
            if self.links: self.links[-1] = (href, text, self.links[-1][2])
            self.in_link = False


def _attachment_links(source: str, page_url: str) -> list[str]:
    parser = _Page(); parser.feed(source)
    return list(dict.fromkeys(urljoin(page_url, html.unescape(href)) for href, _, _ in parser.links
                                    if "dlgdownloadfileannoncement" in href.casefold()))


def parse_page(source: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse all notice rows and an exposed next-page link from one page."""
    page = _Page(); page.feed(source)
    records: list[dict[str, Any]] = []
    for row in page.rows:
        cells = [x.strip() for x in row["_cells"].split("\n") if x.strip()]
        if not cells: continue
        # The source has varied table layouts; retain its full row and map only
        # fields clearly labelled in a row/header when known.
        if len(cells) < 2: continue
        title = cells[1] if len(cells) >= 4 else cells[0]
        low = title.casefold()
        if low in {"anuncio", "anuncios", "título", "titulo", "descripción"} or low.startswith("copyright"):
            continue
        onclick = html.unescape(row.get("_onclick", ""))
        target = re.search(r"window\.open\(['\"]([^'\"]+)['\"]", onclick)
        absolute = urljoin(page_url, target.group(1)) if target else page_url
        doc_id = re.search(r"(?:[?&])numint=([A-Za-z0-9-]+)", absolute, re.I)
        identity = doc_id.group(1).lower() if doc_id else title + "|" + "|".join(cells)
        digest = hashlib.sha256((urlparse(page_url).hostname + "|" + identity).encode()).hexdigest()[:20]
        rec: dict[str, Any] = {"id": "valdaliga-tablon-" + digest, "fuente": "tablon_municipal", "url": absolute,
                               "titulo": title, "descripcion": None,
                               "celdas_origen": cells}
        if len(cells) >= 4:
            rec["procedencia"] = cells[2]
            rec["categoria"] = cells[3]
        for value in cells[:1]:
            m = re.search(r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{4}|\d{4}-\d{2}-\d{2})\b", value)
            if m:
                parsed = _iso(m.group(1))
                if parsed and "fecha_publicacion" not in rec: rec["fecha_publicacion"] = parsed
        if len(cells) >= 4:
            rec["fecha_publicacion"] = _iso(cells[0].split()[0]) or rec.get("fecha_publicacion")
        records.append(rec)
    next_url = None
    for href, label, rel in page.links:
        if href and (rel.casefold() == "next" or label.casefold() in {"siguiente", "»", "›", "next"}):
            next_url = urljoin(page_url, html.unescape(href)); break
    return records, next_url


class ValdaligaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.aytovaldaliga.org/")

    @staticmethod
    def _fetch(url: str, opener: Any) -> tuple[str, str]:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with opener.open(req, timeout=30) as response:
            raw = response.read(3_000_001)
            if len(raw) > 3_000_000: raise ValueError("Respuesta del tablón supera 3 MB")
            charset = response.headers.get_content_charset() or "utf-8"
            return raw.decode(charset, "replace"), response.geturl()

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The official menu opens a session-bound listing in a separate window.
        context = ssl.create_default_context()
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(), urllib.request.HTTPSHandler(context=context))
        landing, landing_url = self._fetch(board_url, opener)
        match = re.search(r"href=[\"']([^\"']*enlacePortada=tablon[^\"']*)[\"']", landing, re.I)
        if not match:
            raise RuntimeError(f"La sede no expone el enlace público al tablón: {board_url}")
        listing = urljoin(landing_url, html.unescape(match.group(1)))
        first, listing_url = self._fetch(listing, opener)
        # The office server may redirect to its shared publication host.
        records, next_url = parse_page(first, listing_url)
        if not records:
            raise RuntimeError(f"El tablón no ha confirmado una lista completa ni un vacío oficial: {listing}")
        all_rows: dict[str, dict[str, Any]] = {r["id"]: r for r in records}
        # The source exposes an advanced-search postback separately from the
        # public list. Until that search can be queried as a complete archive,
        # do not label the ordinary listing a complete historical capture.
        archive_search = "búsqueda avanzada" in first.casefold() or "busqueda avanzada" in first.casefold()
        seen = {listing_url}; pages = 1; truncated = archive_search
        while next_url:
            if next_url in seen or pages >= 100:
                truncated = True; break
            seen.add(next_url)
            try: body, final_url = self._fetch(next_url, opener)
            except Exception:
                truncated = True; break
            rows, following = parse_page(body, final_url); pages += 1
            if not rows:
                truncated = True; break
            for row in rows: all_rows.setdefault(row["id"], row)
            if following == next_url:
                truncated = True; break
            next_url = following
        # Detail views contain downloadable attachments and are public source
        # pages. Retain their URLs; failures leave a visible partial-state flag.
        for rec in all_rows.values():
            try:
                detail, detail_url = self._fetch(rec["url"], opener)
                rec["adjuntos"] = _attachment_links(detail, detail_url)
            except Exception:
                rec["adjuntos"] = []
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=pages - 1, truncated=truncated)

    def backfill_licencias(self, out_jsonl): return {"status": "disabled", "rows": 0}
    def update_licencias(self, out_jsonl, state_path): return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl): return {"status": "disabled", "rows": 0}
    def update_proyectos(self, out_jsonl, state_path): return self.backfill_proyectos(out_jsonl)
