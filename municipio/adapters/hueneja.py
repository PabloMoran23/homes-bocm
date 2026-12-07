"""Official Huéneja notice board and its municipal website mirror."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SITE = "https://hueneja.es/participacion/anuncios/"
BOARD = "https://hueneja.sedelectronica.es/board/"
UA = "homes-municipio-hueneja/1.0"


def parse_site_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse all municipal announcement cards and expose an optional next page."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for item in soup.select(".resultados_listado li, ul.listado > li"):
        link = item.select_one('a.enlace_elemento[href], a[href*="/participacion/anuncios/"]')
        if not link:
            continue
        href = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(href)
        if parsed.hostname not in {"hueneja.es", "www.hueneja.es"} or parsed.path.rstrip("/") == "/participacion/anuncios":
            continue
        heading = item.select_one(".titulo_elemento, h1, h2, h3, h4")
        title = heading.get_text(" ", strip=True) if heading else link.get("title", "")
        date_node = item.select_one(".fecha_elemento, time[datetime], time")
        date_text = ""
        if date_node:
            date_text = date_node.get("datetime") or date_node.get_text(" ", strip=True)
        date = _date_iso(date_text)
        key = "hueneja-web-" + hashlib.sha256(href.split("?")[0].encode()).hexdigest()[:20]
        records[key] = {
            "id": key, "fuente": "web_municipal", "url": href.split("?")[0],
            "titulo": title or href.rstrip("/").rsplit("/", 1)[-1].replace("-", " "),
            **({"fecha_publicacion": date} if date else {}),
        }
    next_url = None
    for a in soup.select('a[rel="next"], .pagination a, a.next, a[aria-label*="iguiente"]'):
        href = a.get("href")
        if href:
            candidate = urljoin(page_url, href)
            if urlparse(candidate).hostname in {"hueneja.es", "www.hueneja.es"}:
                next_url = candidate
                break
    return list(records.values()), next_url


def _date_iso(value: str) -> str | None:
    value = value.strip()
    iso = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", value)
    if iso:
        return value
    m = re.search(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})", value)
    if m:
        d, mo, y = m.groups()
        return f"{y}-{int(mo):02d}-{int(d):02d}"
    m = re.search(r"(\d{1,2})\s+([A-Za-záéíóúñ]+)\s+(\d{4})", value, re.I)
    months = {"enero":1,"febrero":2,"marzo":3,"abril":4,"mayo":5,"junio":6,"julio":7,"agosto":8,"septiembre":9,"octubre":10,"noviembre":11,"diciembre":12}
    if m and m.group(2).lower() in months:
        d, mo, y = m.groups()
        return f"{y}-{months[mo.lower()]:02d}-{int(d):02d}"
    return None


class HuenejaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        by_id = {row["id"]: row for row in board.anuncios}
        visited = set()
        page_url: str | None = SITE
        clicks = board.clicks
        truncated = board.truncated
        session = requests.Session()
        while page_url:
            if page_url in visited:
                truncated = True
                break
            visited.add(page_url)
            try:
                response = session.get(page_url, timeout=30, headers={"User-Agent": UA})
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                break
            rows, next_page = parse_site_page(response.text, response.url)
            for row in rows:
                by_id.setdefault(row["id"], row)
            clicks += 1
            page_url = next_page
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return self._empty(out_jsonl, "The official planning page has no reliable planning inventory/feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path, reason: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}
