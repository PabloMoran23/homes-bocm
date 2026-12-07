"""Capture Benidoleig's official notice board and its municipal archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://benidoleig.sedelectronica.es/board/"
ARCHIVE_URL = "https://www.benidoleig.es/category/noticias/tablon-de-anuncios/"
SITE_HOST = "www.benidoleig.es"
MAX_ARCHIVE_PAGES = 100
USER_AGENT = "homes-municipio-benidoleig/1.0"


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
        if not match:
            return None
        try:
            return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
        except ValueError:
            return None


def parse_archive_page(document: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse all posts and the next archive page link, without topic filtering."""
    soup = BeautifulSoup(document, "html.parser")
    rows = []
    for article in soup.select("article"):
        title_link = article.select_one("h1 a[href], h2 a[href], h3 a[href]")
        if not title_link:
            continue
        title = title_link.get_text(" ", strip=True)
        post_url = urljoin(page_url, title_link["href"]).split("#", 1)[0]
        if urlparse(post_url).hostname != SITE_HOST:
            continue
        time_tag = article.select_one("time[datetime]")
        date_value = _iso_date((time_tag or {}).get("datetime") or (time_tag or {}).get_text(" ", strip=True))
        category_links = article.select('a[rel="category tag"], .cat-links a')
        categories = list(dict.fromkeys(a.get_text(" ", strip=True) for a in category_links if a.get_text(strip=True)))
        excerpt = article.select_one(".entry-summary, .entry-content, .excerpt")
        description = excerpt.get_text(" ", strip=True) if excerpt else None
        key = "benidoleig-web-" + hashlib.sha256(post_url.encode("utf-8")).hexdigest()[:24]
        rows.append({
            "id": key,
            "fuente": "web_municipal_tablon",
            "url": post_url,
            "url_fuente": page_url,
            "titulo": title,
            "fecha_publicacion": date_value,
            "categoria": categories,
            "descripcion": description,
            "adjuntos": [],
        })
    next_link = None
    for link in soup.select(".pagination a[href], .nav-links a[href], a.next.page-numbers"):
        label = link.get_text(" ", strip=True).lower()
        if "siguiente" in label or "next" in label or "next" in " ".join(link.get("class", [])).lower():
            next_link = urljoin(page_url, link["href"])
            break
    if next_link and urlparse(next_link).hostname != SITE_HOST:
        next_link = None
    return rows, next_link


def parse_post(document: str, row: dict) -> dict:
    """Add source description and document links from the official post page."""
    soup = BeautifulSoup(document, "html.parser")
    main = soup.select_one(".entry-content, .site-main") or soup
    heading = main.select_one("h1")
    if heading and not row.get("titulo"):
        row["titulo"] = heading.get_text(" ", strip=True)
    time_tag = main.select_one("time[datetime]")
    if time_tag:
        row["fecha_publicacion"] = _iso_date(time_tag.get("datetime") or time_tag.get_text(" ", strip=True))
    paragraphs = [p.get_text(" ", strip=True) for p in main.select("p")]
    if paragraphs:
        row["descripcion"] = "\n".join(text for text in paragraphs if text) or row.get("descripcion")
    attachments = []
    for link in main.select("a[href]"):
        target = urljoin(row["url"], link["href"])
        parsed = urlparse(target)
        path = parsed.path.lower()
        if parsed.hostname == SITE_HOST and ("/wp-content/uploads/" in path or path.endswith((".pdf", ".doc", ".docx", ".xls", ".xlsx", ".odt", ".zip"))):
            attachments.append({"titulo": link.get_text(" ", strip=True) or None, "url": target})
    row["adjuntos"] = list({item["url"]: item for item in attachments}.values())
    return row


class BenidoleigAyuntamientoAdapter(AyuntamientoAdapter):
    """Shared Gestiona board plus all pages in the municipality's own archive."""

    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.benidoleig.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        records: dict[str, dict] = {}
        truncated = False
        clicks = 0
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
            records.update((row["id"], row) for row in board.anuncios)
            clicks += board.clicks
            truncated |= board.truncated
        except Exception:
            # Keep a successful municipal archive capture if the shared board is down.
            truncated = True

        headers = {"User-Agent": self.config.get("user_agent", USER_AGENT)}
        next_url: str | None = ARCHIVE_URL
        seen_pages: set[str] = set()
        pages = 0
        while next_url and pages < MAX_ARCHIVE_PAGES:
            canonical_page = next_url.split("#", 1)[0]
            if canonical_page in seen_pages:
                truncated = True
                break
            seen_pages.add(canonical_page)
            try:
                response = requests.get(canonical_page, timeout=30, headers=headers)
                response.raise_for_status()
                if urlparse(response.url).hostname != SITE_HOST:
                    raise ValueError("unexpected archive redirect")
                page_rows, following = parse_archive_page(response.text, response.url)
            except Exception:
                truncated = True
                break
            pages += 1
            clicks += 1
            if not page_rows:
                # This archive's pagination controls advertised another page.
                # An empty fetched page is not proof that the archive ended.
                truncated = True
                next_url = following
                continue
            for row in page_rows:
                try:
                    post = requests.get(row["url"], timeout=30, headers=headers)
                    post.raise_for_status()
                    if urlparse(post.url).hostname != SITE_HOST:
                        raise ValueError("unexpected post redirect")
                    row = parse_post(post.text, row)
                    clicks += 1
                except Exception:
                    truncated = True
                records.setdefault(row["id"], row)
            next_url = following
        if next_url:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
