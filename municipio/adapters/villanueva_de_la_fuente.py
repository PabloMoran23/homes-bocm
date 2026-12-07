"""Lectores de publicaciones municipales de Villanueva de la Fuente."""

from __future__ import annotations

import hashlib
import re
import time
from datetime import datetime
from typing import Callable
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_PAGINATION = re.compile(r"(?:\?|&)\_page=(\d+)")
_LABELS = {
    "bandos": "Bandos",
    "ordenanzas-fiscales": "Ordenanzas fiscales",
    "ordenanzas-generales": "Ordenanzas generales",
    "empleo-publico": "Empleo público",
    "empleo-privado": "Empleo privado",
    "subvenciones-ayudas": "Subvenciones y ayudas",
    "becas": "Becas",
    "licitaciones": "Licitaciones",
}


def _iso_date(text: str) -> str | None:
    match = _DATE.search(text)
    if not match:
        return None
    day, month, year = (int(value) for value in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _source_label(url: str) -> str:
    path = urlparse(url).path.rstrip("/")
    return _LABELS.get(path.split("/")[-1], "Publicación municipal")


def parse_archive_page(page: str, page_url: str, source_url: str) -> list[dict]:
    """Parse visible publication entries from one official CMS archive page."""
    soup = BeautifulSoup(page, "html.parser")
    main = soup.select_one("main") or soup
    rows: dict[str, dict] = {}
    for anchor in main.select("a[href]"):
        href = anchor.get("href", "").strip()
        title = anchor.get_text(" ", strip=True)
        if not href or not title or href.startswith("#"):
            continue
        absolute = urljoin(page_url, href).split("#", 1)[0]
        parsed = urlparse(absolute)
        source_host = urlparse(source_url).hostname
        if parsed.scheme not in {"http", "https"} or parsed.hostname != source_host:
            continue
        if "_page" in parse_qs(parsed.query) or absolute.rstrip("/") == source_url.rstrip("/"):
            continue
        context = anchor.find_parent(["tr", "article", "li", "div"]) or anchor.parent
        context_text = context.get_text(" ", strip=True) if context else title
        date = _iso_date(context_text)
        identity = absolute
        record_id = "vdf-web-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
        row = {
            "id": record_id,
            "fuente": "web_municipal",
            "sede": source_host,
            "url": absolute,
            "titulo": title,
            "categoria": _source_label(source_url),
            "fecha_publicacion": date,
            "descripcion": context_text if context_text != title else None,
            "archivo": absolute if parsed.path.lower().endswith((".pdf", ".doc", ".docx", ".odt")) else None,
            "fuente_url": source_url,
        }
        rows.setdefault(record_id, row)
    return list(rows.values())


def _next_page(page: str, current_url: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    current = parse_qs(urlparse(current_url).query).get("_page", ["1"])[0]
    try:
        current_n = int(current)
    except ValueError:
        current_n = 1
    for anchor in soup.select("a[href]"):
        href = anchor.get("href", "")
        match = _PAGINATION.search(href)
        if match and int(match.group(1)) > current_n:
            return urljoin(current_url, href)
        if anchor.get_text(" ", strip=True) in {"›", "Next", "Siguiente"} and href not in {"", "#"}:
            return urljoin(current_url, href)
    return None


def read_archive(
    source_url: str,
    *,
    fetch: Callable[[str], str],
    max_pages: int = 100,
) -> tuple[list[dict], int, bool]:
    """Read all pages from one municipal WordPress list; return rows, pages, gap."""
    rows: dict[str, dict] = {}
    current_url = source_url
    visited: set[str] = set()
    pages = 0
    truncated = False
    while current_url and pages < max_pages:
        normalized = current_url.split("#", 1)[0]
        if normalized in visited:
            truncated = True
            break
        visited.add(normalized)
        try:
            page = fetch(normalized)
        except Exception:  # noqa: BLE001 - preserve partial coverage and mark it
            truncated = True
            break
        pages += 1
        for row in parse_archive_page(page, normalized, source_url):
            rows.setdefault(row["id"], row)
        current_url = _next_page(page, normalized)
    if current_url and pages >= max_pages:
        truncated = True
    return list(rows.values()), pages, truncated


class VillanuevaDeLaFuenteAdapter(AyuntamientoAdapter):
    """Capture the official Gestiona board and municipal publication archives."""

    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self._last_anuncios_meta: dict = {}

    def read_anuncios(self, board_url: str) -> BoardResult:
        result = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.1)),
            timeout=float(self.config.get("timeout_s", 30)),
        )
        combined = {row["id"]: row for row in result.anuncios}
        truncated = result.truncated
        pages_visited: dict[str, int] = {}
        archive_urls = self.config.get("archive_urls") or []

        def fetch(url: str) -> str:
            response = requests.get(
                url, timeout=float(self.config.get("timeout_s", 30)),
                headers={"User-Agent": "homes-municipio-villanueva-de-la-fuente/1.0"},
            )
            response.raise_for_status()
            return response.text

        for source_url in archive_urls:
            rows, pages, gap = read_archive(
                source_url,
                fetch=fetch,
                max_pages=int(self.config.get("max_archive_pages", 100)),
            )
            pages_visited[source_url] = pages
            truncated = truncated or gap
            for row in rows:
                combined.setdefault(row["id"], row)
            delay = float(self.config.get("request_delay_s", 0.1))
            if delay:
                time.sleep(delay)

        self._last_anuncios_meta = {
            "board_clicks": result.clicks,
            "archive_pages": pages_visited,
        }
        return BoardResult(
            board_url=board_url,
            anuncios=list(combined.values()),
            clicks=result.clicks + sum(pages_visited.values()),
            truncated=truncated,
        )

    def backfill_licencias(self, out_jsonl):
        return {"status": "ok", "rows": 0}

    def update_licencias(self, out_jsonl, state_path):
        return {"status": "ok", "rows": 0}

    def backfill_proyectos(self, out_jsonl):
        return {"status": "ok", "rows": 0}

    def update_proyectos(self, out_jsonl, state_path):
        return {"status": "ok", "rows": 0}
