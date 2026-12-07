"""Cabanas municipal notices: Gestiona board plus the official Bandos archive."""
from __future__ import annotations

import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BANDOS_API = "https://cabanas.gal/wp-json/wp/v2/posts"
BANDOS_CATEGORY = 42  # Official WordPress category slug "bandos".
BANDOS_ARCHIVE = "https://cabanas.gal/category/bandos/"
PAGE_SIZE = 50
MAX_PAGES = 100
USER_AGENT = "homes-municipio-cabanas/1.0"


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _plain(fragment: str) -> str:
    parser = _Text()
    parser.feed(fragment or "")
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()


def _links(fragment: str) -> list[str]:
    class LinkParser(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.values: list[str] = []

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            if tag.lower() == "a":
                href = dict(attrs).get("href")
                if href and href.startswith(("https://", "http://")):
                    self.values.append(href)

    parser = LinkParser()
    parser.feed(fragment or "")
    return list(dict.fromkeys(parser.values))


def _fetch_page(page: int, *, opener=urlopen) -> tuple[list[dict[str, Any]], int, int]:
    query = urlencode({"categories": BANDOS_CATEGORY, "per_page": PAGE_SIZE, "page": page})
    request = Request(
        f"{BANDOS_API}?{query}",
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    with opener(request, timeout=30) as response:
        payload = json.loads(response.read(2_000_001).decode("utf-8"))
        if not isinstance(payload, list):
            raise ValueError("Bandos API returned a non-list response")
        total_pages = int(response.headers.get("X-WP-TotalPages", "0"))
        total_items = int(response.headers.get("X-WP-Total", "-1"))
        if total_pages < 1 or total_items < 0:
            raise ValueError("Bandos API omitted pagination totals")
        return payload, total_pages, total_items


def parse_bando(post: dict[str, Any]) -> dict[str, Any]:
    """Convert one official Bandos archive entry to the shared notice shape."""
    post_id = str(post.get("id") or "").strip()
    title = _plain((post.get("title") or {}).get("rendered", ""))
    url = str(post.get("link") or "").strip()
    if not post_id.isdigit() or not title or not url.startswith("https://cabanas.gal/"):
        raise ValueError("Bandos item has no stable ID, title or official URL")
    date_value = (post.get("date") or "")[:10]
    published = None
    try:
        published = date.fromisoformat(date_value).isoformat()
    except ValueError:
        pass
    content = (post.get("content") or {}).get("rendered", "")
    excerpt = (post.get("excerpt") or {}).get("rendered", "")
    return {
        "id": "cabanas-bando-wp-" + post_id,
        "fuente": "web_municipal_bandos",
        "fuente_original": "web_municipal_bandos",
        "sede": "cabanas.gal",
        "documento_id": post_id,
        "url": url,
        "titulo": title,
        "fecha_publicacion": published,
        "categoria": "Bandos",
        "descripcion": _plain(content) or _plain(excerpt),
        "adjuntos": _links(content),
    }


class CabanasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://cabanas.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        notices: dict[str, dict[str, Any]] = {}
        truncated = False
        visited = 0
        try:
            board = read_board(board_url, user_agent=self.config.get("user_agent", USER_AGENT))
            visited += board.clicks + 1
            truncated = board.truncated
            for notice in board.anuncios:
                notice.setdefault("fuente_original", notice.get("fuente", "gestiona"))
                notices.setdefault(notice["id"], notice)
        except Exception:  # noqa: BLE001 - preserve the other official source on a partial failure
            truncated = True

        try:
            api_total: int | None = None
            seen_pages: set[tuple[str, ...]] = set()
            seen_post_ids: set[str] = set()
            for page in range(1, MAX_PAGES + 1):
                posts, total_pages, total_items = _fetch_page(page)
                visited += 1
                if api_total is None:
                    api_total = total_items
                elif api_total != total_items:
                    truncated = True
                    break
                page_ids = tuple(str(post.get("id") or "") for post in posts)
                if page_ids in seen_pages:
                    truncated = True
                    break
                seen_pages.add(page_ids)
                for post in posts:
                    post_id = str(post.get("id") or "")
                    if post_id in seen_post_ids:
                        truncated = True
                        continue
                    seen_post_ids.add(post_id)
                    notice = parse_bando(post)
                    notices.setdefault(notice["id"], notice)
                if page >= total_pages:
                    if len(seen_post_ids) != api_total:
                        truncated = True
                    break
                if page == MAX_PAGES:
                    truncated = True
        except (HTTPError, URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError):
            truncated = True

        return BoardResult(
            board_url=board_url,
            anuncios=list(notices.values()),
            clicks=visited,
            truncated=truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public granted-licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified individual planning-project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
