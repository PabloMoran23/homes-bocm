"""Municipal notice-board union for Benijófar.

Reads the public Gestiona board and the municipality's dedicated WordPress
"Tablón" archive. It does not classify notices or apply subject/date filters.
"""
from __future__ import annotations

import hashlib
import json
import re
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://benijofar.sedelectronica.es/board/"
ARCHIVE_URL = "https://www.benijofar.es/category/noticias/tablon/"
WP_API = "https://www.benijofar.es/wp-json/wp/v2"
USER_AGENT = "homes-municipio-benijofar/1.0"
MAX_ARCHIVE_PAGES = 100


def _plain(value: str) -> str:
    return " ".join(BeautifulSoup(unescape(value or ""), "html.parser").get_text(" ").split())


def _attachments(content_html: str, post_url: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(content_html or "", "html.parser")
    out: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(post_url, anchor["href"].strip())
        if urlparse(href).scheme not in ("http", "https"):
            continue
        label = anchor.get_text(" ", strip=True)
        path = urlparse(href).path.lower()
        if re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods|zip)(?:$|/)", path) or "wp-content/uploads/" in path:
            out.setdefault(href, {"titulo": label or href.rsplit("/", 1)[-1], "url": href})
    return list(out.values())


def parse_wordpress_posts(
    posts: list[dict[str, Any]], category_names: dict[int, str] | None = None,
) -> list[dict[str, Any]]:
    """Convert one API page of official archive posts to stable notice records."""
    records: dict[str, dict[str, Any]] = {}
    for post in posts:
        post_id = post.get("id")
        link = str(post.get("link") or "")
        if not isinstance(post_id, int) or not link.startswith("https://www.benijofar.es/"):
            continue
        title = _plain((post.get("title") or {}).get("rendered", ""))
        if not title:
            continue
        published = str(post.get("date", ""))
        date = published[:10] if re.match(r"^\d{4}-\d{2}-\d{2}T", published) else None
        excerpt = _plain((post.get("excerpt") or {}).get("rendered", ""))
        content = (post.get("content") or {}).get("rendered", "")
        categories = [
            (category_names or {}).get(category_id, str(category_id))
            for category_id in post.get("categories", [])
            if isinstance(category_id, int)
        ]
        if "Tablón" not in categories:
            categories.append("Tablón")
        ident = f"benijofar-web-tablon-{post_id}"
        records[ident] = {
            "id": ident,
            "fuente": "web_municipal_tablon",
            "sede": "www.benijofar.es",
            "documento_id": str(post_id),
            "url": link,
            "source_url": ARCHIVE_URL,
            "titulo": title,
            "fecha_publicacion": date,
            "categoria": "Tablón",
            "categorias": categories,
            "descripcion": excerpt or None,
            "adjuntos": _attachments(content, link),
        }
    return list(records.values())


def _archive_page_url(category_id: int, page: int) -> str:
    return f"{WP_API}/posts?categories={category_id}&per_page=100&page={page}&_fields=id,date,link,title,excerpt,content,categories"


def _category_url() -> str:
    return f"{WP_API}/categories?slug=tablon&_fields=id,count,link,name,slug"


def _category_names_url(ids: list[int]) -> str:
    include = ",".join(str(value) for value in sorted(set(ids)))
    return f"{WP_API}/categories?include={include}&per_page=100&_fields=id,name"


def read_wordpress_archive(
    *,
    get_json: Callable[[str], tuple[list[dict[str, Any]], dict[str, str]]] | None = None,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Read every page in the municipal Tablón category archive.

    WordPress exposes pagination through X-WP-TotalPages. A missing/invalid
    response, repeated page, or configured page cap is reported as truncated.
    """
    if get_json is None:
        def get_json(url: str) -> tuple[list[dict[str, Any]], dict[str, str]]:
            response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, list):
                raise ValueError("WordPress Tablón API response is not a list")
            return data, dict(response.headers)

    records: dict[str, dict[str, Any]] = {}
    raw_posts: list[dict[str, Any]] = []
    visited_signatures: set[tuple[str, ...]] = set()
    total_pages: int | None = None
    pages = 0
    truncated = False
    expected_count: int | None = None
    try:
        categories, _ = get_json(_category_url())
        category = next((row for row in categories if row.get("slug") == "tablon" and row.get("link") == ARCHIVE_URL), None)
        category_id = category.get("id") if category else None
        if not isinstance(category_id, int):
            return BoardResult(ARCHIVE_URL, [], 0, True)
        if isinstance(category.get("count"), int):
            expected_count = category["count"]
    except Exception:
        return BoardResult(ARCHIVE_URL, [], 0, True)
    for page in range(1, max_pages + 1):
        try:
            posts, headers = get_json(_archive_page_url(category_id, page))
        except Exception:
            truncated = True
            break
        pages += 1
        raw_pages = headers.get("X-WP-TotalPages", headers.get("x-wp-totalpages"))
        if raw_pages is None:
            truncated = True
            break
        try:
            reported = int(raw_pages)
            total_pages = max(1, reported)
        except (TypeError, ValueError):
            truncated = True
            break
        raw_posts.extend(posts)
        page_rows = parse_wordpress_posts(posts)
        signature = tuple(row["id"] for row in page_rows)
        if signature and signature in visited_signatures:
            truncated = True
            break
        visited_signatures.add(signature)
        for row in page_rows:
            records.setdefault(row["id"], row)
        if not posts:
            # A genuinely empty category is valid only when API reports one page.
            if total_pages > page:
                truncated = True
            break
        if page >= total_pages:
            break
    else:
        truncated = total_pages is None or pages < total_pages
    if total_pages is not None and pages < total_pages:
        truncated = True
    category_ids = [
        category_id
        for post in raw_posts
        for category_id in post.get("categories", [])
        if isinstance(category_id, int)
    ]
    if category_ids:
        try:
            categories, _ = get_json(_category_names_url(category_ids))
            category_names = {
                row["id"]: row["name"] for row in categories
                if isinstance(row.get("id"), int) and isinstance(row.get("name"), str)
            }
            if len(category_names) < len(set(category_ids)):
                truncated = True
            records = {row["id"]: row for row in parse_wordpress_posts(raw_posts, category_names)}
        except Exception:
            truncated = True
    if expected_count is not None and len(records) != expected_count:
        truncated = True
    return BoardResult(ARCHIVE_URL, list(records.values()), max(0, pages - 1), truncated)


class BenijofarAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://benijofar.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona handles the session-bound “Mostrar más” pagination. The
        # municipal CMS archive is a second official public list and is paged
        # through WordPress's public API. Preserve all rows from healthy sources.
        results: list[BoardResult] = []
        failed = False
        try:
            results.append(read_board(board_url or BOARD_URL, delay_s=0.2))
        except Exception:
            failed = True
        archive = read_wordpress_archive()
        results.append(archive)
        failed = failed or archive.truncated

        by_id: dict[str, dict[str, Any]] = {}
        by_url: set[str] = set()
        for result in results:
            for record in result.anuncios:
                url = str(record.get("url") or "")
                if record["id"] in by_id or (url and url in by_url):
                    continue
                by_id[record["id"]] = record
                if url:
                    by_url.add(url)
        clicks = sum(result.clicks for result in results)
        truncated = failed or any(result.truncated for result in results)
        return BoardResult(board_url=board_url or BOARD_URL, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
