"""Capture all public notices from Negreira's official SXC notice board."""
from __future__ import annotations

import hashlib
import re
import time
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.concellodenegreira.es/sxc/gl/informacion/tablon/index.html"
_BASE_HOST = "sede.concellodenegreira.es"
_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def _iso(text: str | None) -> str | None:
    match = _DATE.search(text or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _safe_url(url: str, base: str) -> str | None:
    absolute = urljoin(base, url)
    parsed = urlparse(absolute)
    if parsed.scheme != "https" or parsed.hostname not in {_BASE_HOST, "www.concellodenegreira.gal", "concellodenegreira.gal"}:
        return None
    return absolute


def _page_records(markup: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    soup = BeautifulSoup(markup, "html.parser")
    rows: list[dict[str, Any]] = []
    for block in soup.select(".noticia"):
        link = block.select_one("h3 a[href]")
        if link is None:
            continue
        detail_url = _safe_url(link.get("href", ""), page_url)
        if not detail_url or "/informacion/tablon/" not in urlparse(detail_url).path:
            continue
        category = link.get_text(" ", strip=True)
        children = block.find_all("p", recursive=False)
        published = _iso(children[0].get_text(" ", strip=True)) if children else None
        description = children[1].get_text(" ", strip=True) if len(children) > 1 else None
        title = description or category
        key = hashlib.sha256((urlparse(detail_url).netloc + urlparse(detail_url).path).encode()).hexdigest()[:24]
        rows.append({
            "id": f"negreira-sxc-{key}",
            "fuente": "sxc_negreira",
            "sede": urlparse(detail_url).netloc,
            "documento_id": urlparse(detail_url).path.rsplit("/", 1)[-1].removesuffix(".html"),
            "url": detail_url,
            "titulo": title,
            "categoria": category or None,
            "descripcion": description,
            "fecha_publicacion": published,
        })
    pages = []
    for a in soup.select("#pagination a[href]"):
        target = _safe_url(a.get("href", ""), page_url)
        if target and urlparse(target).path == urlparse(BOARD_URL).path:
            if urlparse(target).query in {"page=1", ""}:
                target = BOARD_URL
            pages.append(target)
    return rows, pages


def _enrich(record: dict[str, Any], markup: str, detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(markup, "html.parser")
    heading = soup.select_one(".col-7 h2") or soup.find("h2")
    if heading:
        record["categoria"] = heading.get_text(" ", strip=True) or record.get("categoria")
    detail_date = soup.select_one(".col-7 + .col-5")
    if detail_date:
        candidate = _iso(detail_date.get_text(" ", strip=True))
        if candidate:
            record["fecha_publicacion"] = candidate
    # The paragraph immediately before the article is the published notice title.
    article = soup.select_one(".article")
    if article:
        before = article.find_previous_sibling("p")
        if before:
            record["titulo"] = before.get_text(" ", strip=True) or record["titulo"]
        raw_text = article.get_text(" ", strip=True)
        expediente = re.search(r"\bEXP\s*:\s*([A-Z0-9/.-]+)", raw_text, re.I)
        if expediente:
            record["expediente"] = expediente.group(1)
        attachments = []
        receipts = []
        for a in article.select("a[href]"):
            href = _safe_url(a.get("href", ""), detail_url)
            if not href:
                continue
            item = {"titulo": a.get("title") or a.get_text(" ", strip=True), "url": href}
            if "SELLADO_ANUNCIO" in href or "xustificante" in (a.get("title", "").lower()):
                receipts.append(item)
            elif "/downloads/Tablon/" in urlparse(href).path:
                attachments.append(item)
        if attachments:
            record["adjuntos"] = attachments
        if receipts:
            record["justificantes_publicacion"] = receipts
        record["descripcion"] = record.get("descripcion") or raw_text or None
    return record


class NegreiraAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the complete paginated municipal board and its published documents."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sede.concellodenegreira.es")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "homes-municipio-negreira/1.0"})

    @staticmethod
    def parse_page(markup: str, page_url: str = BOARD_URL):
        return _page_records(markup, page_url)

    @staticmethod
    def parse_detail(markup: str, record: dict[str, Any], detail_url: str):
        return _enrich(dict(record), markup, detail_url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        if _safe_url(board_url, board_url) != BOARD_URL:
            raise ValueError(f"Unexpected Negreira board URL: {board_url}")
        pending = [BOARD_URL]
        visited_pages: set[str] = set()
        rows: dict[str, dict[str, Any]] = {}
        truncated = False
        max_pages = 100
        while pending:
            page_url = pending.pop(0)
            if page_url in visited_pages:
                continue
            if len(visited_pages) >= max_pages:
                truncated = True
                break
            visited_pages.add(page_url)
            try:
                response = self.session.get(page_url, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != _BASE_HOST:
                    raise ValueError(f"Unexpected redirect from board: {response.url}")
            except (requests.RequestException, ValueError):
                truncated = True
                continue
            page_rows, page_links = _page_records(response.text, response.url)
            if not page_rows:
                # The SXC endpoint repeats page 1 for out-of-range numbers.
                if page_url == BOARD_URL or page_links:
                    truncated = True
                continue
            for row in page_rows:
                rows.setdefault(row["id"], row)
            for link in page_links:
                if link not in visited_pages and link not in pending:
                    pending.append(link)
        for record in list(rows.values()):
            try:
                detail = self.session.get(record["url"], timeout=30)
                detail.raise_for_status()
                if urlparse(detail.url).hostname != _BASE_HOST:
                    raise ValueError(f"Unexpected notice redirect: {detail.url}")
                rows[record["id"]] = _enrich(record, detail.text, detail.url)
            except (requests.RequestException, ValueError):
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, len(visited_pages) - 1), truncated=truncated)

    # Negreira has no public licence register configured in this batch.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified continuous municipal planning inventory; only individual planning notices are in the all-subject notice board."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
