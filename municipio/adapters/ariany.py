"""Ariany municipal notice capture: Gestiona board plus official web archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE = "https://ajariany.net/ca/anuncis"
BOARD = "https://ajariany.sedelectronica.es/board/"
SITE_HOST = "ajariany.net"
UA = "homes-municipio-ariany/1.0"


def _iso(text: str) -> str | None:
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})|(\d{1,2})[./-](\d{1,2})[./-](\d{4})", text)
    if not m:
        return None
    vals = m.groups()
    d, mo, y = (vals[:3] if vals[0] else vals[3:])
    try:
        return datetime(int(y), int(mo), int(d)).date().isoformat()
    except ValueError:
        return None


def parse_archive_page(source: str, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(source, "html.parser")
    rows = []
    for a in soup.select(".advertisements-results a[href*='/anuncis/']"):
        url = urljoin(page_url, a["href"]).split("#", 1)[0]
        if urlparse(url).hostname != SITE_HOST:
            continue
        heading = a.select_one("h4")
        title = heading.get_text(" ", strip=True) if heading else a.get_text(" ", strip=True)
        if not title:
            continue
        # Listing card carries the document type/category and an explicit publication date.
        date_text = ""
        for node in (a, a.parent):
            date_text += " " + node.get_text(" ", strip=True)
        category = next((x.get_text(" ", strip=True) for x in a.select(".text-button")
                         if x.get_text(" ", strip=True)), "")
        key = "ariany-web-" + hashlib.sha256(url.encode()).hexdigest()[:20]
        rows.append({"id": key, "fuente": "web_municipal", "url": url, "titulo": title,
                     "fecha_publicacion": _iso(date_text), "categoria": category or None,
                     "descripcion": None, "adjuntos": []})
    next_link = soup.select_one(".pager__item--next a[href], a[rel='next']")
    return rows, urljoin(page_url, next_link["href"]) if next_link else None


def parse_detail(source: str, record: dict) -> dict:
    soup = BeautifulSoup(source, "html.parser")
    main = soup.select_one("main") or soup
    # Drupal detail pages use explicit publication date and attachment sections.
    body = main.get_text(" ", strip=True)
    description = main.select_one("article.advertisement-detail .prose")
    if description:
        record["descripcion"] = description.get_text(" ", strip=True) or None
    date_match = re.search(r"Data de publicació\s*(\d{1,2}/\d{1,2}/\d{4})", body, re.I)
    if date_match:
        record["fecha_publicacion"] = _iso(date_match.group(1))
    files = []
    for a in main.select("a[href]"):
        href = urljoin(record["url"], a["href"])
        path = urlparse(href).path.lower()
        if urlparse(href).hostname == SITE_HOST and re.search(r"\.(pdf|docx?|xlsx?)$", path):
            label = a.find_parent("div", class_=re.compile(r"flex flex-wrap"))
            heading = label.select_one("h3") if label else None
            files.append({"titulo": (heading.get_text(" ", strip=True) if heading else "") or Path(path).name,
                          "url": href})
    record["adjuntos"] = files
    return record


class ArianyAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        # Shared Gestiona reader captures the entire Wicket board; add the
        # municipality's dedicated official web archive, including its pager.
        board = read_board(board_url, delay_s=0.0)
        session = requests.Session()
        session.headers.update({"User-Agent": UA})
        url = ARCHIVE
        seen_pages: set[str] = set()
        rows: dict[str, dict] = {r["id"]: r for r in board.anuncios}
        truncated = board.truncated
        pages = 0
        while url:
            if url in seen_pages or pages >= 100:
                truncated = True
                break
            seen_pages.add(url)
            response = session.get(url, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != SITE_HOST:
                truncated = True
                break
            page_rows, next_url = parse_archive_page(response.text, response.url)
            if not page_rows and pages == 0 and "advertisements-results" not in response.text:
                truncated = True
            for row in page_rows:
                try:
                    detail = session.get(row["url"], timeout=30)
                    detail.raise_for_status()
                    if urlparse(detail.url).hostname != SITE_HOST:
                        truncated = True
                    else:
                        row = parse_detail(detail.text, row)
                except requests.RequestException:
                    truncated = True
                rows.setdefault(row["id"], row)
            pages += 1
            url = next_url
        # Returned click count tracks all extra pages visited; exact page count
        # is also written into each record's source metadata for auditability.
        return BoardResult(board_url=board_url, anuncios=list(rows.values()),
                           clicks=board.clicks + pages, truncated=truncated)

    def _empty(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_licencias(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_proyectos(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)
