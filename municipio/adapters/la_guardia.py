"""Readers for La Guardia's official Gestiona board and municipal post archive."""
from __future__ import annotations

import hashlib
import html
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_HOST = "laguardiatoledo.es"
WP_POSTS_URL = "https://laguardiatoledo.es/wp-json/wp/v2/posts"
WP_PAGE_SIZE = 100
WP_MAX_PAGES = 30
USER_AGENT = "homes-municipio-anuncios/1.0"


def _plain(fragment: str) -> str:
    return re.sub(r"\s+", " ", BeautifulSoup(html.unescape(fragment or ""), "html.parser").get_text(" ", strip=True)).strip()


def parse_municipal_post(post: dict[str, Any]) -> dict[str, Any]:
    """Convert one unfiltered public WordPress post into the shared notice shape."""
    post_id = str(post["id"])
    link = str(post.get("link") or "")
    if urlparse(link).hostname not in {MUNICIPAL_HOST, f"www.{MUNICIPAL_HOST}"}:
        raise ValueError(f"Unexpected municipal post URL: {link}")
    date_match = re.match(r"^(\d{4}-\d{2}-\d{2})", str(post.get("date") or ""))
    embedded_terms = (post.get("_embedded") or {}).get("wp:term") or []
    categories = [
        term.get("name", "")
        for group in embedded_terms
        for term in group
        if term.get("taxonomy") == "category" and term.get("name")
    ]
    content = post.get("content", {}).get("rendered", "")
    soup = BeautifulSoup(html.unescape(content), "html.parser")
    attachments: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        target = anchor["href"].strip()
        if urlparse(target).scheme not in {"http", "https"}:
            continue
        attachments.setdefault(target, {"titulo": anchor.get_text(" ", strip=True), "url": target})
    stable_id = "laguardia-web-" + hashlib.sha256(f"{MUNICIPAL_HOST}|{post_id}".encode()).hexdigest()[:20]
    result: dict[str, Any] = {
        "id": stable_id,
        "fuente": "web_municipal",
        "fuente_publicacion": "archivo_web_municipal",
        "sede": MUNICIPAL_HOST,
        "documento_id": post_id,
        "url": link,
        "titulo": _plain(post.get("title", {}).get("rendered", "")),
        "fecha_publicacion": date_match.group(1) if date_match else None,
        "descripcion": _plain(post.get("excerpt", {}).get("rendered", "")),
        "categorias": categories,
    }
    if len(categories) == 1:
        result["categoria"] = categories[0]
    if attachments:
        result["adjuntos"] = list(attachments.values())
    return result


def _empty(path: Path) -> dict[str, int | bool]:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("", encoding="utf-8")
    return {"count": 0, "written": 0, "disabled": True}


class LaGuardiaAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the official board plus every post in the official public archive.

    The Gestiona board uses the repository's shared session-aware reader.
    The municipal site's public WordPress REST archive is paged in full and is
    not filtered by date, category, or subject.
    """

    def _read_wordpress_archive(self) -> tuple[list[dict[str, Any]], int, bool]:
        rows: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False
        page = 1
        expected_pages: int | None = None
        while page <= WP_MAX_PAGES:
            response = requests.get(
                WP_POSTS_URL,
                params={"per_page": WP_PAGE_SIZE, "page": page, "_embed": 1},
                timeout=30,
                headers={"User-Agent": USER_AGENT},
            )
            response.raise_for_status()
            if urlparse(response.url).hostname not in {MUNICIPAL_HOST, f"www.{MUNICIPAL_HOST}"}:
                raise ValueError(f"Unexpected WordPress archive redirect: {response.url}")
            posts = response.json()
            if not isinstance(posts, list):
                raise ValueError("Municipal WordPress API returned a non-list page")
            pages_visited += 1
            try:
                expected_pages = int(response.headers.get("X-WP-TotalPages", ""))
            except ValueError:
                expected_pages = None
            for post in posts:
                record = parse_municipal_post(post)
                rows.setdefault(record["id"], record)
            if expected_pages is not None:
                if page >= expected_pages:
                    break
            elif len(posts) < WP_PAGE_SIZE:
                break
            page += 1
        else:
            truncated = True
        if expected_pages is not None and pages_visited < expected_pages:
            truncated = True
        return list(rows.values()), pages_visited, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        try:
            board = read_board(board_url, insecure_ssl=self.config.get("insecure_ssl") is True)
            rows.update({row["id"]: {**row, "fuente_publicacion": "tablon_gestiona"} for row in board.anuncios})
            clicks += board.clicks
            truncated |= board.truncated
        except Exception:  # noqa: BLE001 - keep other official source available
            truncated = True
        try:
            web_rows, pages, web_truncated = self._read_wordpress_archive()
            rows.update({row["id"]: row for row in web_rows})
            clicks += max(0, pages - 1)
            truncated |= web_truncated
        except Exception:  # noqa: BLE001 - include board records if archive fails
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path):
        return _empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return _empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return _empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return _empty(out_jsonl)
