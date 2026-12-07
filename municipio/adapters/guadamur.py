"""Public Guadamur notice capture: Gestiona board plus municipal web archive."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://www.guadamur.es/anuncios/"
EMPLOYMENT_URL = "https://www.guadamur.es/empleo-publico-2/"
ARCHIVE_HOST = "www.guadamur.es"
MAX_ARCHIVE_PAGES = 30


def parse_archive_page(source_url: str, html: str) -> tuple[list[dict], str | None]:
    """Return every linked public notice in the page's main archive accordion."""
    soup = BeautifulSoup(html, "html.parser")
    article = soup.select_one("article")
    if article is None:
        raise ValueError(f"Municipal archive page has no article: {source_url}")
    records: list[dict] = []
    items = article.select(".elementor-accordion-item")
    if items:
        sections = []
        for item in items:
            heading = item.select_one(".elementor-tab-title")
            content = item.select_one(".elementor-tab-content")
            if content is not None:
                sections.append((heading.get_text(" ", strip=True) if heading else None, content))
    else:
        # Dedicated municipal employment publication page, distinct from the
        # independent procurement service. Retain all attachment links shown.
        content = article.select_one(".entry-content") or article
        heading = content.select_one("h1, h2, h3")
        sections = [(heading.get_text(" ", strip=True) if heading else None, content)]
    for category, content in sections:
        for anchor in content.select("a[href]"):
            label = anchor.get_text(" ", strip=True)
            target = urljoin(source_url, anchor["href"])
            parsed = urlparse(target)
            if parsed.hostname not in {ARCHIVE_HOST, "guadamur.es"} or "/wp-content/uploads/" not in parsed.path:
                continue
            if parsed.scheme not in {"http", "https"}:
                continue
            # Attachment links are the published records exposed by this archive.
            # Preserve the source label and do not infer a publication date from
            # a media upload directory.
            canonical = parsed._replace(scheme="https", query="", fragment="").geturl()
            if not label:
                label = Path(parsed.path).name
            stable_id = "guadamur-web-" + hashlib.sha256(canonical.encode()).hexdigest()[:20]
            records.append({
                "id": stable_id,
                "fuente": "web_municipal",
                "origen_fuente": "archivo municipal de anuncios",
                "url": canonical,
                "url_fuente": source_url,
                "titulo": label,
                "categoria": category,
                "fecha_publicacion": None,
                "fecha_fin": None,
            })

    next_link = soup.select_one(
        "nav.navigation.pagination a.next, .nav-links a.next, a[rel='next']"
    )
    next_url = urljoin(source_url, next_link["href"]) if next_link and next_link.get("href") else None
    if next_url and urlparse(next_url).hostname not in {ARCHIVE_HOST, "guadamur.es"}:
        next_url = None
    return records, next_url


def read_archive(
    archive_url: str = ARCHIVE_URL,
    *,
    fetch=requests.get,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> tuple[list[dict], int, bool]:
    """Read all exposed archive pages; a repeated URL, cap or fetch failure is partial."""
    records: dict[str, dict] = {}
    visited: set[str] = set()
    current: str | None = archive_url
    truncated = False
    pages = 0
    while current and pages < max_pages:
        if current in visited:
            truncated = True
            break
        visited.add(current)
        try:
            response = fetch(current, timeout=30, headers={"User-Agent": "homes-municipio-guadamur/1.0"})
            response.raise_for_status()
        except Exception:
            truncated = True
            break
        parsed_url = urlparse(response.url or current)
        if parsed_url.hostname not in {ARCHIVE_HOST, "guadamur.es"}:
            truncated = True
            break
        rows, next_url = parse_archive_page(response.url or current, response.text)
        pages += 1
        for row in rows:
            records.setdefault(row["id"], row)
        current = next_url
    if current and pages >= max_pages:
        truncated = True
    return list(records.values()), pages, truncated


class GuadamurAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.guadamur.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        archive: list[dict] = []
        pages = 0
        archive_truncated = False
        for source in (ARCHIVE_URL, EMPLOYMENT_URL):
            rows, source_pages, source_truncated = read_archive(source)
            archive.extend(rows)
            pages += source_pages
            archive_truncated = archive_truncated or source_truncated
        by_id = {row["id"]: row for row in board.anuncios}
        for row in archive:
            by_id.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=board.clicks + max(0, pages - 2),
            truncated=board.truncated or archive_truncated,
        )

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl, "No se ha verificado un registro público de licencias concedidas")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl, "No se ha verificado un inventario fiable de proyectos urbanísticos")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
