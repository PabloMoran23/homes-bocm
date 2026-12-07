"""Public notice capture for Altorricón's official board surfaces."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_BOARD = "https://www.xn--altorricn-d7a.es/tabl%C3%B3n-de-anuncios"
GESTIONA_BOARD = "https://altorricon.sedelectronica.es/board/"
HOST = "www.xn--altorricn-d7a.es"
MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
          "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
          "octubre": 10, "noviembre": 11, "diciembre": 12}
NEXT_RE = re.compile(r"\bSiguiente\b", re.I)


def _date(value: str) -> str | None:
    m = re.search(r"(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s+(?:de\s+)?(\d{4})", value.lower())
    if not m:
        return None
    month = MONTHS.get(m.group(2).replace("á", "a"))
    if not month:
        return None
    try:
        return date(int(m.group(3)), month, int(m.group(1))).isoformat()
    except ValueError:
        return None


def parse_municipal_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for a in soup.select('a.card-title[href*="/content/id/"]'):
        title = a.get_text(" ", strip=True)
        if not title:
            continue
        card = a.find_parent(class_="card") or a.parent
        card_text = card.get_text(" ", strip=True)
        url = urljoin(page_url, a["href"])
        if urlparse(url).hostname != HOST:
            continue
        doc_id = re.search(r"/content/id/(\d+)", urlparse(url).path)
        if not doc_id:
            continue
        rows.append({"id": "altorricon-liferay-" + doc_id.group(1), "fuente": "ayuntamiento_altorricon",
                     "documento_id": doc_id.group(1), "titulo": title, "url": url,
                     "fecha_publicacion": _date(card_text), "tablon_url": MUNICIPAL_BOARD,
                     "descripcion": None, "categoria": None, "procedimiento": None,
                     "expediente": None, "adjuntos": []})
    next_url = None
    for a in soup.select("a[href]"):
        if NEXT_RE.search(a.get_text(" ", strip=True)) and a["href"] not in ("", "#") and not a["href"].lower().startswith("javascript:"):
            target = urljoin(page_url, unescape(a["href"]))
            if urlparse(target).hostname == HOST:
                next_url = target
            break
    return rows, next_url


def _detail(row: dict[str, Any], session: requests.Session) -> bool:
    """Enrich from the actual notice page; false means its page failed."""
    response = session.get(row["url"], timeout=30)
    response.raise_for_status()
    if urlparse(response.url).hostname != HOST:
        return False
    soup = BeautifulSoup(response.text, "html.parser")
    # Liferay content is represented by the article portlet body; exclude site nav.
    body = soup.select_one(".journal-content-article") or soup.select_one("main")
    if body:
        row["descripcion"] = body.get_text(" ", strip=True) or None
        links = []
        for a in body.select("a[href]"):
            target = urljoin(response.url, a["href"])
            if urlparse(target).scheme in ("http", "https"):
                links.append({"titulo": a.get_text(" ", strip=True) or target, "url": target})
        row["adjuntos"] = links
    # The source list has the only documented publication date. Do not infer more.
    return True


def read_all(board_url: str, *, fetch=requests.get, shared_reader=read_board) -> BoardResult:
    """Union the active Gestiona board and all pages of the official web archive."""
    records: dict[str, dict[str, Any]] = {}
    clicks = 0
    truncated = False
    try:
        current = shared_reader(board_url)
        clicks += current.clicks
        truncated |= current.truncated
        for row in current.anuncios:
            records.setdefault(row["id"], row)
    except Exception:
        truncated = True

    session = requests.Session()
    session.headers.update({"User-Agent": "homes-municipio-altorricon/1.0"})
    url: str | None = MUNICIPAL_BOARD
    seen_pages: set[str] = set()
    seen_ids: set[str] = set()
    while url:
        if url in seen_pages:
            truncated = True
            break
        seen_pages.add(url)
        try:
            response = fetch(url, timeout=30, headers={"User-Agent": "homes-municipio-altorricon/1.0"})
            response.raise_for_status()
            if urlparse(response.url).hostname != HOST:
                raise ValueError("unexpected redirect off municipal host")
            page_rows, next_url = parse_municipal_page(response.text, response.url)
            if not page_rows:
                raise ValueError("municipal archive page has no notice cards")
        except Exception:
            truncated = True
            break
        clicks += 1
        for row in page_rows:
            seen_ids.add(row["id"])
            try:
                if not _detail(row, session):
                    truncated = True
            except Exception:
                truncated = True
            records.setdefault(row["id"], row)
        url = next_url
    return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)


class AltorriconAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_all(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable public municipal planning feed verified; the urbanism page is informational, not an inventory of planning instruments or proceedings."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public municipal licence register."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
