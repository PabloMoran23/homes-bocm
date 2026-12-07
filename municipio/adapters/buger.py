"""Capture Búger's current Gestiona board and its official web notice archive."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD = "https://buger.sedelectronica.es/board/"
ARCHIVE = "https://ajbuger.net/ca/anuncis"
UA = "homes-municipio-buger/1.0"


def _iso(text: str) -> str | None:
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if not m:
        return None
    try:
        return datetime(int(m[3]), int(m[2]), int(m[1])).date().isoformat()
    except ValueError:
        return None


def parse_archive_page(body: str, page_url: str) -> tuple[list[dict], list[str]]:
    soup = BeautifulSoup(body, "html.parser")
    entries = []
    seen = set()
    for a in soup.select('a[href*="/ca/anuncis/"]'):
        href = urljoin(page_url, a["href"])
        if urlparse(href).hostname != "ajbuger.net" or href.rstrip("/") == ARCHIVE:
            continue
        if href in seen:
            continue
        seen.add(href)
        entries.append({"url": href, "titulo": a.get_text(" ", strip=True)})
    next_pages = []
    for a in soup.select(".pager a[href], nav a[href]"):
        label = a.get_text(" ", strip=True).lower()
        href = urljoin(page_url, a["href"])
        if (label in {"next", "siguiente", "següent", "›", "»", "siguiente página"}
                or "page=" in href):
            if urlparse(href).hostname == "ajbuger.net":
                next_pages.append(href)
    return entries, next_pages


def parse_archive_notice(body: str, url: str) -> dict:
    soup = BeautifulSoup(body, "html.parser")
    title = (soup.select_one("h1") or soup.select_one("title"))
    if title is None:
        raise ValueError(f"Archive notice has no title: {url}")
    titulo = title.get_text(" ", strip=True).split(" | Ajuntament")[0].strip()
    text = soup.get_text(" ", strip=True)
    date_match = re.search(r"Data de publicació\s*(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    attachments = []
    for a in soup.select('a[href]'):
        href = urljoin(url, a["href"])
        if (urlparse(href).hostname == "ajbuger.net"
                and "/sites/cilma_buger/files/" in href
                and a.get_text(" ", strip=True).lower() == "descarregar"):
            attachments.append({"titulo": a.get_text(" ", strip=True), "url": href})
    attachments = list({x["url"]: x for x in attachments}.values())
    path_id = urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]
    return {"id": "buger-archive-" + hashlib.sha256(path_id.encode()).hexdigest()[:24],
            "fuente": "ajbuger.net", "url": url, "titulo": titulo,
            "fecha_publicacion": _iso(date_match[1]) if date_match else None,
            "adjuntos": attachments}


class BugerAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = "", *, fetch: Callable | None = None,
                 board_reader: Callable = read_board):
        super().__init__(slug, config, base_url or "https://ajbuger.net")
        self.fetch = fetch or self._fetch
        self.board_reader = board_reader

    @staticmethod
    def _fetch(url: str) -> str:
        r = requests.get(url, timeout=30, headers={"User-Agent": UA})
        r.raise_for_status()
        return r.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        current = self.board_reader(board_url)
        records = {r["id"]: r for r in current.anuncios}
        queue = [ARCHIVE]
        visited_pages, visited_notices = set(), set()
        truncated = current.truncated
        while queue:
            page = queue.pop(0)
            if page in visited_pages:
                truncated = True
                continue
            visited_pages.add(page)
            try:
                listing, more = parse_archive_page(self.fetch(page), page)
                queue.extend(x for x in more if x not in visited_pages)
            except Exception:
                truncated = True
                continue
            for entry in listing:
                url = entry["url"]
                if url in visited_notices:
                    continue
                visited_notices.add(url)
                try:
                    row = parse_archive_notice(self.fetch(url), url)
                    records.setdefault(row["id"], row)
                except Exception:
                    truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()),
                           clicks=current.clicks + len(visited_pages), truncated=truncated)

    @staticmethod
    def _empty(path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl): return self._empty(out_jsonl)
    def update_licencias(self, out_jsonl, state_path): return self._empty(out_jsonl)
    def backfill_proyectos(self, out_jsonl): return self._empty(out_jsonl)
    def update_proyectos(self, out_jsonl, state_path): return self._empty(out_jsonl)
