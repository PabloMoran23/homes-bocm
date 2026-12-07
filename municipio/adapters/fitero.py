"""Read Fitero's complete public municipal notice archive and highlights."""
from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://fitero.es"
ARCHIVE = f"{BASE}/category/tablon/"
HIGHLIGHTS = f"{BASE}/tablon/"
API = f"{BASE}/wp-json/wp/v2"
PAGE_SIZE = 100
MAX_PAGES = 2000


def _plain(value: str) -> str:
    class Text(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.parts: list[str] = []

        def handle_data(self, data: str) -> None:
            self.parts.append(data)

    parser = Text()
    parser.feed(value or "")
    return re.sub(r"\s+", " ", html.unescape(" ".join(parser.parts))).strip()


def _links(value: str, base: str) -> list[str]:
    links = []
    for raw in re.findall(r"\bhref\s*=\s*['\"]([^'\"]+)['\"]", value or "", re.I):
        url = urllib.parse.urljoin(base, html.unescape(raw))
        if urllib.parse.urlsplit(url).scheme in {"http", "https"} and url not in links:
            links.append(url)
    return links


class _PostIds(HTMLParser):
    """Find post IDs in the official /tablon/ page's WordPress card classes."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids: list[int] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        classes = dict(attrs).get("class") or ""
        # The landing page itself also carries ``post-<page id>`` in its CSS
        # classes. Only the displayed WordPress post cards belong in this list.
        if "type-post" not in classes.split():
            return
        for match in re.finditer(r"(?:^|\s)post-(\d+)(?:\s|$)", classes):
            value = int(match.group(1))
            if value not in self.ids:
                self.ids.append(value)


def parse_post(post: dict[str, Any], category_names: dict[int, str] | None = None) -> dict[str, Any]:
    """Map a WordPress post into the shared announcement row contract."""
    post_id = int(post["id"])
    title = _plain((post.get("title") or {}).get("rendered", ""))
    if not title:
        raise ValueError(f"WordPress post {post_id} has no title")
    content_html = (post.get("content") or {}).get("rendered", "")
    excerpt_html = (post.get("excerpt") or {}).get("rendered", "")
    desc = _plain(content_html) or _plain(excerpt_html)
    date_value = str(post.get("date") or "")
    published = date_value[:10] if re.match(r"^\d{4}-\d\d-\d\d(?:T|$)", date_value) else None
    categories = [int(x) for x in post.get("categories", [])]
    names = [category_names[c] for c in categories if category_names and c in category_names]
    content_links = _links(content_html, str(post.get("link") or BASE))
    return {
        "id": f"fitero-wp-{post_id}",
        "fuente": "fitero_wordpress_tablon",
        "documento_id": str(post_id),
        "url": str(post.get("link") or ARCHIVE),
        "fuente_url": ARCHIVE,
        "titulo": title,
        "fecha_publicacion": published,
        "categoria": ", ".join(names) if names else None,
        "categorias_originales": categories,
        "descripcion": desc or None,
        "procedimiento": None,
        "expediente": None,
        "adjuntos": content_links,
    }


class FiteroAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the WordPress Tablón category archive and its highlight page.

    The category's exposed REST collection uses the same public WordPress
    pagination as the 211-page HTML archive. ``/tablon/`` is also read because
    it is linked as the municipality's Tablón de Noticias; its featured post
    IDs are resolved through the public post endpoint and deduplicated.
    """
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or BASE)
        self.last_capture: dict[str, Any] = {}

    @staticmethod
    def parse_highlight_ids(page: str) -> list[int]:
        parser = _PostIds()
        parser.feed(page)
        return parser.ids

    @staticmethod
    def _json_request(url: str, fetch: Callable[[urllib.request.Request], tuple[bytes, Any]]) -> tuple[Any, Any]:
        body, headers = fetch(urllib.request.Request(url, headers={"User-Agent": "homes-municipio-fitero/1.0", "Accept": "application/json,text/html"}))
        return json.loads(body.decode("utf-8")), headers

    def read_anuncios(self, board_url: str) -> BoardResult:
        opener = urllib.request.urlopen

        def fetch(request: urllib.request.Request) -> tuple[bytes, Any]:
            with opener(request, timeout=40) as response:
                return response.read(), response.headers

        return self._read(board_url, fetch=fetch)

    def _read(self, board_url: str, *, fetch: Callable[[urllib.request.Request], tuple[bytes, Any]]) -> BoardResult:
        truncated = False
        partial_reasons: list[str] = []
        failed_urls: list[str] = []
        calls = 0
        visited: list[str] = []
        posts: dict[int, dict[str, Any]] = {}
        category_names: dict[int, str] = {}
        category_id: int | None = None
        try:
            categories, _ = self._json_request(f"{API}/categories?slug=tablon", fetch)
            calls += 1
            visited.append(f"{API}/categories?slug=tablon")
            matches = [c for c in categories if c.get("slug") == "tablon"]
            if len(matches) != 1:
                raise ValueError("Fitero WordPress category 'tablon' is missing or ambiguous")
            category_id = int(matches[0]["id"])
            category_names[category_id] = str(matches[0].get("name") or "Tablón")
        except Exception:
            self.last_capture = {"archive_pages": 0, "archive_total_pages": None,
                                 "requests": calls, "visited": visited,
                                 "partial_reasons": ["category discovery failed"]}
            return BoardResult(board_url=board_url, anuncios=[], clicks=calls, truncated=True)

        page = 1
        total_pages: int | None = None
        expected_total: int | None = None
        while page <= MAX_PAGES:
            # Keep the payload bounded. The response fields still include every
            # item-level source value needed here; embedded user/term metadata
            # only made the origin server take tens of seconds per page.
            url = f"{API}/posts?categories={category_id}&per_page={PAGE_SIZE}&page={page}&_fields=id,date,link,title,content,excerpt,categories"
            try:
                data, headers = self._json_request(url, fetch)
                calls += 1
                visited.append(url)
                if not isinstance(data, list):
                    raise ValueError("WordPress posts endpoint did not return a list")
                if total_pages is None:
                    raw_total = headers.get("X-WP-TotalPages")
                    if raw_total is None:
                        raise ValueError("WordPress archive omitted pagination total")
                    total_pages = int(raw_total)
                    raw_count = headers.get("X-WP-Total")
                    expected_total = int(raw_count) if raw_count is not None else None
                for post in data:
                    posts.setdefault(int(post["id"]), post)
                if page >= total_pages:
                    break
                if not data:
                    truncated = True
                    partial_reasons.append(f"archive page {page} returned no rows before the declared end")
                    break
                page += 1
            except Exception as exc:
                truncated = True
                failed_urls.append(url)
                partial_reasons.append(f"archive page {page} failed: {type(exc).__name__}")
                break
        else:
            truncated = True
            partial_reasons.append(f"archive pagination exceeded {MAX_PAGES} pages")
        if total_pages is not None and total_pages > MAX_PAGES:
            truncated = True
            partial_reasons.append(f"archive declares {total_pages} pages, cap is {MAX_PAGES}")
        if expected_total is not None and len(posts) != expected_total:
            truncated = True
            partial_reasons.append(f"archive returned {len(posts)} unique posts, header declares {expected_total}")

        # Also capture any posts shown on the official notice-board landing page
        # that are not in the archive category, following each exposed post ID.
        try:
            req = urllib.request.Request(HIGHLIGHTS, headers={"User-Agent": "homes-municipio-fitero/1.0"})
            body, _ = fetch(req)
            calls += 1
            visited.append(HIGHLIGHTS)
            highlight_ids = self.parse_highlight_ids(body.decode("utf-8", "replace"))
        except Exception:
            highlight_ids = []
            truncated = True
            failed_urls.append(HIGHLIGHTS)
            partial_reasons.append("official highlights page failed")
        for post_id in highlight_ids:
            if post_id in posts:
                continue
            url = f"{API}/posts/{post_id}"
            try:
                post, _ = self._json_request(url, fetch)
                calls += 1
                visited.append(url)
                posts[post_id] = post
            except Exception as exc:
                truncated = True
                failed_urls.append(url)
                partial_reasons.append(f"highlight post {post_id} failed: {type(exc).__name__}")

        ids = sorted({int(cat) for post in posts.values() for cat in post.get("categories", [])})
        missing = [cat for cat in ids if cat not in category_names]
        if missing:
            url = f"{API}/categories?include={','.join(str(x) for x in missing)}&per_page=100"
            try:
                terms, _ = self._json_request(url, fetch)
                calls += 1
                visited.append(url)
                category_names.update({int(t["id"]): str(t["name"]) for t in terms})
            except Exception as exc:
                truncated = True
                failed_urls.append(url)
                partial_reasons.append(f"category metadata request failed: {type(exc).__name__}")
        rows = [parse_post(post, category_names) for post in posts.values()]
        rows.sort(key=lambda row: (row.get("fecha_publicacion") or "", row["id"]), reverse=True)
        self.last_capture = {
            "archive_pages": page if total_pages is not None else 0,
            "archive_total_pages": total_pages,
            "highlight_ids": len(highlight_ids),
            "requests": calls,
            "visited": visited,
            "failed_urls": failed_urls,
            "partial_reasons": partial_reasons,
        }
        return BoardResult(board_url=board_url, anuncios=rows, clicks=max(0, calls - 1), truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No public register of granted licences verified"}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable public municipal planning feed verified"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
