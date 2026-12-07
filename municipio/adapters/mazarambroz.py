"""Capture the complete municipal notice archive and its Gestiona mirror."""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://mazarambroz.net/ayuntamiento/administracion-y-gestion/tablon-de-anuncios"
GESTIONA_URL = "https://mazarambroz.sedelectronica.es/board/"
USER_AGENT = "homes-municipio-mazarambroz/1.0"
MAX_PAGES = 100


def parse_archive_page(source_url: str, page_url: str, markup: str) -> tuple[list[dict], str | None, int | None]:
    """Parse one Joomla archive page and return articles, next URL and page count."""
    soup = BeautifulSoup(markup, "html.parser")
    rows = []
    for article in soup.select("article"):
        heading = article.select_one("h2 a[href], h3 a[href]")
        if not heading:
            continue
        article_url = urljoin(page_url, heading.get("href", ""))
        parsed = urlparse(article_url)
        if parsed.hostname not in {"mazarambroz.net", "www.mazarambroz.net"}:
            continue
        title = heading.get_text(" ", strip=True)
        date_el = article.select_one("time[datetime]")
        published = (date_el.get("datetime", "")[:10] if date_el else None)
        if published and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", published):
            published = None
        category_el = article.select_one(".category-name [itemprop=genre]")
        category = category_el.get_text(" ", strip=True) if category_el else None
        attachments = []
        for a in article.select("a[href]"):
            href = urljoin(page_url, a.get("href", ""))
            if urlparse(href).hostname in {"mazarambroz.net", "www.mazarambroz.net"} and href != article_url:
                # The category and article self-links are navigation, not attachments.
                if href.rstrip("/") != source_url.rstrip("/") and not href.startswith(source_url + "?"):
                    attachments.append({"titulo": a.get_text(" ", strip=True), "url": href})
        attachments = list({x["url"]: x for x in attachments}.values())
        identity = parsed.path.rstrip("/") or article_url
        record_id = "mazarambroz-web-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
        row = {
            "id": record_id,
            "fuente": "web_municipal",
            "url": article_url,
            "url_fuente": source_url,
            "titulo": title,
            "fecha_publicacion": published,
        }
        if category:
            row["categoria"] = category
        if attachments:
            row["adjuntos"] = attachments
        rows.append(row)

    next_url = None
    for a in soup.select("a[href]"):
        label = a.get_text(" ", strip=True).lower()
        if label in {"siguiente", "next"}:
            href = a.get("href", "")
            if href and href != "#":
                next_url = urljoin(page_url, href)
                break
    page_count = None
    match = re.search(r"P[aá]gina\s+\d+\s+de\s+(\d+)", soup.get_text(" ", strip=True), re.I)
    if match:
        page_count = int(match.group(1))
    return rows, next_url, page_count


class MazarambrozAyuntamientoAdapter(AyuntamientoAdapter):
    """Read all pages from the town website and the official Gestiona board."""

    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://mazarambroz.net")

    @staticmethod
    def _fetch(url: str) -> str:
        response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname not in {"mazarambroz.net", "www.mazarambroz.net"}:
            raise ValueError(f"Unexpected archive redirect: {response.url}")
        return response.text

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[str], str] | None = None,
        gestiona_reader: Callable = read_board,
        delay_s: float = 0.1,
        max_pages: int = MAX_PAGES,
        evidence_dir: str | Path | None = None,
    ) -> BoardResult:
        fetch = fetch or self._fetch
        records: dict[str, dict] = {}
        visited: set[str] = set()
        current = board_url or ARCHIVE_URL
        truncated = False
        pages = 0
        expected_pages = None
        evidence_path = Path(evidence_dir) if evidence_dir else None
        if evidence_path:
            evidence_path.mkdir(parents=True, exist_ok=True)
        while current and pages < max_pages:
            canonical = current
            if canonical in visited:
                truncated = True
                break
            visited.add(canonical)
            try:
                markup = fetch(current)
            except Exception:
                if pages == 0:
                    raise
                truncated = True
                break
            pages += 1
            if evidence_path:
                (evidence_path / f"archive-page-{pages:03d}.html").write_text(markup, encoding="utf-8")
            rows, next_url, count = parse_archive_page(ARCHIVE_URL, current, markup)
            if expected_pages is None:
                expected_pages = count
            if not rows:
                # An empty archive page cannot establish that the previously observed archive is complete.
                truncated = True
                break
            for row in rows:
                records.setdefault(row["id"], row)
            if next_url and urlparse(next_url).hostname not in {"mazarambroz.net", "www.mazarambroz.net"}:
                truncated = True
                break
            current = next_url
            if current:
                time.sleep(delay_s)
        if current:
            truncated = True
        if expected_pages is not None and pages < expected_pages:
            truncated = True

        # Article detail pages can expose descriptions and file links omitted from
        # the compact archive cards, so visit every discovered item as well.
        for row in list(records.values()):
            try:
                detail_markup = fetch(row["url"])
            except Exception:
                truncated = True
                continue
            detail = BeautifulSoup(detail_markup, "html.parser")
            article = detail.select_one("article")
            if not article:
                truncated = True
                continue
            body = article.select_one(".article-content, .article-fulltext, .item-page, .article-intro")
            if body:
                description = body.get_text(" ", strip=True)
                if description and description.lower() not in {"ver documento", "descargar fichero"}:
                    row["descripcion"] = description
            attachment_map = {item["url"]: item for item in row.get("adjuntos", [])}
            for link in article.select("a[href]"):
                href = urljoin(row["url"], link.get("href", ""))
                parsed_link = urlparse(href)
                if parsed_link.hostname not in {"mazarambroz.net", "www.mazarambroz.net"}:
                    continue
                if re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods|zip)(?:$|\?)", parsed_link.path, re.I):
                    attachment_map.setdefault(href, {"titulo": link.get_text(" ", strip=True), "url": href})
            if attachment_map:
                row["adjuntos"] = list(attachment_map.values())

        # Gestiona is a distinct official municipal board; union its records with the website archive.
        try:
            mirror = gestiona_reader(GESTIONA_URL, delay_s=delay_s)
        except Exception:
            mirror = None
            truncated = True
        if mirror:
            truncated = truncated or mirror.truncated
            for row in mirror.anuncios:
                # Shared Gestiona IDs are already stable and source-qualified.
                records.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url or ARCHIVE_URL,
            anuncios=list(records.values()),
            clicks=max(0, pages - 1) + (mirror.clicks if mirror else 0),
            truncated=truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
