"""Cuerva notices from the municipal WordPress archive and Gestiona board."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://cuerva.sedelectronica.es/board/"
ARCHIVE_URL = "https://cuerva.es/tablon-de-anuncios/"
API_URL = "https://cuerva.es/wp-json/wp/v2/posts"
CATEGORY_URL = "https://cuerva.es/wp-json/wp/v2/categories"
PAGE_SIZE = 100
MAX_PAGES = 100
USER_AGENT = "homes-municipio-cuerva/1.0"


def _plain(value: str) -> str:
    wrapped = "<div>" + unescape(value or "") + "</div>"
    return " ".join(BeautifulSoup(wrapped, "html.parser").get_text(" ", strip=True).split())


def _date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value[:10]).isoformat()
    except ValueError:
        return None


def _title_key(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", normalized).strip()


def parse_archive_links(page: str, page_url: str = ARCHIVE_URL) -> set[str]:
    """Extract every post exposed in the dedicated municipal notice archive."""
    soup = BeautifulSoup(page, "html.parser")
    links = set()
    for anchor in soup.select("article h2 a[href], article h3 a[href]"):
        target = urljoin(page_url, anchor.get("href", ""))
        parsed = urlparse(target)
        if parsed.scheme == "https" and parsed.hostname == "cuerva.es":
            links.add(target.split("#", 1)[0].rstrip("/") + "/")
    return links


def parse_wordpress_posts(posts: list[dict[str, Any]], categories: dict[int, str]) -> list[dict[str, Any]]:
    """Convert a page from the public WordPress REST archive without topic filters."""
    result: list[dict[str, Any]] = []
    for post in posts:
        post_id = post.get("id")
        title = _plain((post.get("title") or {}).get("rendered", ""))
        target = post.get("link")
        parsed = urlparse(target or "")
        if not post_id or not title or parsed.scheme != "https" or parsed.hostname != "cuerva.es":
            continue
        content = (post.get("content") or {}).get("rendered", "")
        soup = BeautifulSoup(content, "html.parser")
        attachments = []
        seen_files = set()
        for anchor in soup.select("a[href]"):
            file_url = urljoin(target, anchor.get("href", ""))
            file_parsed = urlparse(file_url)
            if file_parsed.scheme not in {"http", "https"} or not file_parsed.hostname:
                continue
            if not (re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods|jpg|jpeg|png|zip)(?:$|[?#])", file_url, re.I)
                    or "/wp-content/uploads/" in file_parsed.path):
                continue
            if file_url in seen_files:
                continue
            seen_files.add(file_url)
            attachments.append({"titulo": _plain(anchor.get_text(" ", strip=True)) or file_url.rsplit("/", 1)[-1], "url": file_url})
        cats = [categories[c] for c in post.get("categories", []) if c in categories]
        result.append({
            "id": f"cuerva-web-post-{post_id}",
            "fuente": "web_municipal",
            "url": target,
            "titulo": title,
            "fecha_publicacion": _date(post.get("date") or post.get("date_gmt")),
            "categoria": ", ".join(cats) if cats else None,
            "descripcion": _plain(content),
            "adjuntos": attachments,
            "wordpress_post_id": str(post_id),
        })
    return result


class CuervaAyuntamientoAdapter(AyuntamientoAdapter):
    """Union of the Gestiona board and all municipal notice archive posts."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://cuerva.es")

    @staticmethod
    def _fetch_json(url: str, params: dict[str, Any] | None = None) -> tuple[Any, requests.Response]:
        response = requests.get(url, params=params, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "cuerva.es":
            raise ValueError(f"Unexpected WordPress API redirect: {response.url}")
        return response.json(), response

    @classmethod
    def _read_archive(
        cls,
        fetch_json: Callable[[str, dict[str, Any] | None], tuple[Any, Any]] | None = None,
        fetch_archive: Callable[[str], str] | None = None,
    ) -> tuple[list[dict[str, Any]], int, bool]:
        fetch_json = fetch_json or cls._fetch_json
        if fetch_archive is None:
            def fetch_archive(url: str) -> str:
                response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                if urlparse(response.url).hostname != "cuerva.es":
                    raise ValueError(f"Unexpected municipal archive redirect: {response.url}")
                return response.text
        archive_links = parse_archive_links(fetch_archive(ARCHIVE_URL))
        if not archive_links:
            raise ValueError("The official notice archive exposed no post links")
        categories_raw, _ = fetch_json(CATEGORY_URL, {"per_page": 100})
        categories = {int(item["id"]): _plain(item.get("name", "")) for item in categories_raw
                     if isinstance(item, dict) and item.get("id") is not None}
        records: dict[str, dict[str, Any]] = {}
        pages_seen = 0
        truncated = False
        expected_pages: int | None = None
        page = 1
        while page <= MAX_PAGES:
            payload, response = fetch_json(API_URL, {
                "per_page": PAGE_SIZE,
                "page": page,
                "orderby": "date",
                "order": "desc",
            })
            pages_seen += 1
            header = getattr(response, "headers", {}).get("X-WP-TotalPages")
            if header is not None:
                try:
                    declared = int(header)
                except (TypeError, ValueError):
                    truncated = True
                    break
                expected_pages = declared
            if not isinstance(payload, list):
                truncated = True
                break
            for record in parse_wordpress_posts(payload, categories):
                canonical = record["url"].split("#", 1)[0].rstrip("/") + "/"
                if canonical in archive_links:
                    records.setdefault(record["id"], record)
            if expected_pages is None:
                # WordPress omitting pagination metadata is not proof of completion.
                truncated = True
                break
            if page >= expected_pages:
                break
            if not payload:
                truncated = True
                break
            page += 1
        else:
            truncated = True
        if expected_pages is not None and pages_seen < expected_pages:
            truncated = True
        return list(records.values()), max(0, pages_seen - 1), truncated

    @staticmethod
    def _deduplicate(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        merged: dict[tuple[str, str], dict[str, Any]] = {}
        title_dates: dict[str, tuple[str, str]] = {}
        for row in rows:
            pubdate = row.get("fecha_publicacion") or ""
            canonical_url = str(row.get("url") or "").split("#", 1)[0]
            key = ("url", canonical_url) if canonical_url else ("id", str(row.get("id") or ""))
            title_key = _title_key(str(row.get("titulo") or ""))
            title_date = title_key + "|" + pubdate if title_key and pubdate else ""
            if key not in merged and title_date and title_date in title_dates:
                key = title_dates[title_date]
            if key not in merged:
                merged[key] = dict(row)
                if title_date:
                    title_dates[title_date] = key
                continue
            current = merged[key]
            for name, value in row.items():
                if name == "adjuntos":
                    prior = current.get(name, [])
                    urls = {x.get("url") for x in prior}
                    current[name] = prior + [x for x in value or [] if x.get("url") not in urls]
                elif not current.get(name) and value:
                    current[name] = value
            current.setdefault("urls_fuente", [current.get("url")])
            if row.get("url") not in current["urls_fuente"]:
                current["urls_fuente"].append(row["url"])
        return list(merged.values())

    def read_anuncios(self, board_url: str) -> BoardResult:
        records: list[dict[str, Any]] = []
        failures = []
        clicks = 0
        truncated = False
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
            records.extend(board.anuncios)
            clicks += board.clicks
            truncated = truncated or board.truncated
        except Exception as exc:  # retain accessible official mirror results
            failures.append(f"Gestiona {board_url}: {type(exc).__name__}: {exc}")
            truncated = True
        try:
            archive, archive_clicks, archive_truncated = self._read_archive(
                self.config.get("fetch_json"), self.config.get("fetch_archive")
            )
            records.extend(archive)
            clicks += archive_clicks
            truncated = truncated or archive_truncated
        except Exception as exc:  # a failed archive page means partial municipal coverage
            failures.append(f"Archivo municipal {ARCHIVE_URL}: {type(exc).__name__}: {exc}")
            truncated = True
        if not records and failures:
            raise RuntimeError("; ".join(failures))
        return BoardResult(board_url=board_url, anuncios=self._deduplicate(records), clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable current municipal planning inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
