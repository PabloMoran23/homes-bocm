"""Read the public Sedipualba notice board for Munera."""
from __future__ import annotations

import hashlib
import html
import re
import urllib.parse
import urllib.request
from datetime import date
from html.parser import HTMLParser
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://munera.sedipualba.es/tablondeanuncios/"
UA = "homes-municipio-munera/1.0"


def _iso(value: str) -> str | None:
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError:
        return None


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, Any]] = []
        self.current: dict[str, Any] | None = None
        self.in_row = False
        self.in_span = False
        self.in_title = False
        self.text: list[str] = []
        self.hidden: dict[str, str] = {}
        self.page_values: list[str] = []
        self.select = ""
        self.selecting_page = False
        self._active: str | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "input" and a.get("type", "").lower() == "hidden" and a.get("name"):
            self.hidden[a["name"]] = a.get("value", "")
        if tag == "select":
            self.select = a.get("name", "")
            self.selecting_page = self.select.endswith("ddlPaginaAnuncios")
        if tag == "option" and self.selecting_page:
            self.page_values.append(a.get("value", ""))
        if tag == "tr" and "clickable" in a.get("class", ""):
            self.current = {"url": None, "title": "", "fecha_raw": ""}
            self.in_row = True
        if self.in_row and tag == "a" and a.get("href", "").find("/tablondeanuncios/anuncio.aspx?id=") >= 0:
            self.current["url"] = a["href"]
            self.current["title"] = a.get("title", "")
        if self.in_row and tag == "img" and a.get("alt"):
            self.current["title"] = a["alt"]
        if self.in_row and tag == "span" and "lblFecha" in a.get("id", ""):
            self.in_span = True
            self.text = []
        if self.in_row and tag == "td":
            self.in_title = True
            self.text = []

    def handle_data(self, data):
        if self.in_span or self.in_title:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == "span" and self.in_span:
            self.current["fecha_raw"] = " ".join("".join(self.text).split())
            self.in_span = False
        if tag == "td" and self.in_title:
            self.current["title"] = " ".join("".join(self.text).split())
            self.in_title = False
        if tag == "tr" and self.in_row:
            if self.current and self.current.get("url") and self.current.get("title"):
                self.rows.append(self.current)
            self.current = None
            self.in_row = False
        if tag == "select":
            self.selecting_page = False
            self.select = ""


def parse_page(source: str) -> tuple[list[dict[str, Any]], dict[str, str], list[str]]:
    p = _Page()
    p.feed(source)
    out = []
    for r in p.rows:
        m = re.search(r"[?&]id=(\d+)", r["url"])
        if not m:
            continue
        dates = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", r["fecha_raw"])
        out.append({
            "id": "munera-sedipualba-" + m[1], "fuente": "sedipualba",
            "documento_id": m[1], "url": r["url"], "titulo": r["title"],
            "fecha_publicacion": _iso(dates[0]) if dates else None,
            "fecha_fin": _iso(dates[1]) if len(dates) > 1 else None,
            "fecha_raw": r["fecha_raw"],
        })
    return out, p.hidden, p.page_values


class MuneraAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://munera.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())
        def get(url):
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with opener.open(req, timeout=35) as response:
                return response.read(3_000_001).decode(response.headers.get_content_charset() or "utf-8")
        first = get(board_url)
        rows, hidden, page_values = parse_page(first)
        if "AYUNTAMIENTO DE MUNERA" not in first or not rows:
            raise ValueError(f"El tablón oficial no expone anuncios reconocibles: {board_url}")
        by_id = {r["id"]: r for r in rows}
        truncated = False
        clicks = 0
        # Sedipualba exposes a page selector in the public board. Submit each
        # listed page with its current ASP.NET state; page selector values are zero based.
        for value in page_values:
            if value == "0":
                continue
            form = dict(hidden)
            form.update({
                "__EVENTTARGET": "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios",
                "__EVENTARGUMENT": "", "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios": value,
            })
            req = urllib.request.Request(board_url, data=urllib.parse.urlencode(form).encode(),
                    headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded", "Referer": board_url})
            try:
                with opener.open(req, timeout=35) as response:
                    page = response.read(3_000_001).decode(response.headers.get_content_charset() or "utf-8")
                next_rows, _, _ = parse_page(page)
                if not next_rows:
                    truncated = True
                    break
                for row in next_rows:
                    by_id.setdefault(row["id"], row)
                clicks += 1
            except Exception:
                truncated = True
                break
        # The detail pages expose the official attached files and sometimes
        # additional case metadata. Keep the notice in the capture if an
        # individual detail page is temporarily unavailable.
        detail_failed = False
        for rec in by_id.values():
            try:
                detail = get(rec["url"])
                attach = []
                for href in re.findall(r'href=["\']([^"\']*?/tablondeanuncios/documento\.aspx\?[^"\']+)', detail, re.I):
                    link = html.unescape(href).replace("&amp;", "&")
                    attach.append(urllib.parse.urljoin(board_url, link))
                rec["adjuntos"] = list(dict.fromkeys(attach))
                exp = re.search(r"Expediente\s*[:#]?\s*</[^>]+>\s*<[^>]*>([^<]+)", detail, re.I)
                if exp:
                    rec["expediente"] = html.unescape(exp[1]).strip()
            except Exception:
                detail_failed = True
                rec["adjuntos"] = []
        return BoardResult(board_url, list(by_id.values()), clicks, truncated or detail_failed)

    def backfill_licencias(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}
    def update_licencias(self, out_jsonl, state_path): return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable municipal planning feed verified"}
    def update_proyectos(self, out_jsonl, state_path): return self.backfill_proyectos(out_jsonl)
