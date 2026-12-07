"""Capture Luceni's official municipal notice archive and Gestiona board."""
from __future__ import annotations

import html
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SITE = "https://luceni.net"
ARCHIVE_URL = f"{SITE}/categoria/tablon-municipal/"
API_URL = f"{SITE}/wp-json/wp/v2/posts"
USER_AGENT = "homes-municipio-luceni/1.0"
PAGE_SIZE = 100
MAX_PAGES = 100


class _HTMLText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.links: list[str] = []
        self.headings: list[str] = []
        self._heading: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._heading = []
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(html.unescape(href.strip()))

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.parts.append(data.strip())
            if self._heading is not None:
                self._heading.append(data.strip())

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in {"h1", "h2", "h3", "h4", "h5", "h6"} and self._heading is not None:
            heading = re.sub(r"\s+", " ", " ".join(self._heading)).strip()
            if heading:
                self.headings.append(heading)
            self._heading = None


def _rendered(value: Any) -> str:
    parser = _HTMLText()
    parser.feed(str(value or ""))
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()


def _https_links(values: list[str], base_url: str) -> list[str]:
    out: list[str] = []
    for value in values:
        from urllib.parse import urljoin

        absolute = urljoin(base_url, value)
        if urlparse(absolute).scheme in {"http", "https"} and absolute not in out:
            out.append(absolute)
    return out


def _post_categories(post: dict[str, Any]) -> list[str]:
    embedded = post.get("_embedded") or {}
    terms = embedded.get("wp:term") or []
    names = []
    for group in terms:
        if isinstance(group, list):
            names.extend(str(term["name"]) for term in group if term.get("taxonomy") == "category" and term.get("name"))
    return list(dict.fromkeys(names)) or ["Tablón Municipal"]


def parse_posts(posts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalize public WordPress posts without filtering by subject."""
    rows = []
    for post in posts:
        post_id = post.get("id")
        title = _rendered((post.get("title") or {}).get("rendered"))
        permalink = str(post.get("link") or "")
        if not post_id or urlparse(permalink).scheme not in {"http", "https"}:
            continue
        content = (post.get("content") or {}).get("rendered", "")
        excerpt = (post.get("excerpt") or {}).get("rendered", "")
        content_parser = _HTMLText()
        content_parser.feed(str(content))
        if not title:
            title = content_parser.headings[0] if content_parser.headings else _rendered(excerpt)
        if not title:
            # Keep an otherwise public archive record even when WordPress has no title.
            title = f"Publicación municipal {post_id}"
        description = re.sub(r"\s+", " ", " ".join(content_parser.parts)).strip() or _rendered(excerpt)
        raw_date = str(post.get("date") or "")
        published = None
        if raw_date:
            try:
                published = date.fromisoformat(raw_date[:10]).isoformat()
            except ValueError:
                published = None
        row: dict[str, Any] = {
            "id": f"luceni-wp-{post_id}",
            "fuente": "luceni.net",
            "url": permalink,
            "source_url": ARCHIVE_URL,
            "titulo": title,
            "fecha_publicacion": published,
            "categoria": ", ".join(_post_categories(post)),
            "descripcion": description,
            "adjuntos": _https_links(content_parser.links, permalink),
            "documento_id": str(post_id),
        }
        rows.append(row)
    return rows


def _mirror_key(row: dict[str, Any]) -> tuple[str, str] | None:
    title = re.sub(r"\s+", " ", str(row.get("titulo") or "")).strip().casefold()
    published = str(row.get("fecha_publicacion") or "")
    if not title or not published:
        return None
    return title, published


def _fetch_json(url: str) -> tuple[Any, dict[str, str]]:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(request, timeout=40) as response:
        return json.loads(response.read().decode(response.headers.get_content_charset() or "utf-8")), dict(response.headers.items())


def read_sources(
    board_url: str,
    *,
    fetch_json: Callable[[str], tuple[Any, dict[str, str]]] = _fetch_json,
    board_reader: Callable[..., BoardResult] = read_board,
) -> BoardResult:
    """Union the public municipal archive and official Gestiona board."""
    all_rows: dict[str, dict[str, Any]] = {}
    mirror_sources: dict[tuple[str, str], set[str]] = {}
    truncated = False
    clicks = 0
    try:
        board = board_reader(board_url)
        clicks += board.clicks
        truncated |= board.truncated
        for row in board.anuncios:
            key = str(row.get("id") or json.dumps(row, sort_keys=True))
            mirror_key = _mirror_key(row)
            source = str(row.get("fuente") or "gestiona")
            if mirror_key and any(other != source for other in mirror_sources.get(mirror_key, set())):
                continue
            if key not in all_rows:
                all_rows[key] = row
                if mirror_key:
                    mirror_sources.setdefault(mirror_key, set()).add(source)
    except Exception:
        # A failure in the second official source must not suppress the site archive.
        truncated = True

    page = 1
    total_pages: int | None = None
    visited: set[int] = set()
    while page <= MAX_PAGES:
        if page in visited:
            truncated = True
            break
        visited.add(page)
        params = urlencode({"categories": 1, "per_page": PAGE_SIZE, "page": page, "_embed": 1})
        try:
            payload, headers = fetch_json(f"{API_URL}?{params}")
        except (HTTPError, URLError, OSError, ValueError):
            truncated = True
            break
        if not isinstance(payload, list):
            truncated = True
            break
        try:
            pages_header = headers.get("X-WP-TotalPages") or headers.get("x-wp-totalpages")
            count_header = headers.get("X-WP-Total") or headers.get("x-wp-total")
            announced_pages = int(pages_header) if pages_header is not None else None
            announced_count = int(count_header) if count_header is not None else None
            if announced_pages is not None and announced_pages > 0:
                total_pages = announced_pages
            elif announced_pages == 0:
                if page == 1 and announced_count == 0 and not payload:
                    break  # WordPress explicitly confirms an empty archive.
                truncated = True
                break
        except ValueError:
            truncated = True
            break
        parsed_rows = parse_posts(payload)
        if len(parsed_rows) != len(payload):
            truncated = True
        for row in parsed_rows:
            mirror_key = _mirror_key(row)
            source = str(row.get("fuente") or "luceni.net")
            if mirror_key and any(other != source for other in mirror_sources.get(mirror_key, set())):
                continue
            if row["id"] not in all_rows:
                all_rows[row["id"]] = row
                if mirror_key:
                    mirror_sources.setdefault(mirror_key, set()).add(source)
        if total_pages is None:
            # A non-empty page without an archive count cannot prove completeness.
            truncated = True
            break
        if page >= total_pages:
            break
        if not payload:
            truncated = True
            break
        page += 1
        clicks += 1
    if page <= MAX_PAGES and total_pages and page < total_pages:
        truncated = True
    if total_pages and total_pages > MAX_PAGES:
        truncated = True
    return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=clicks, truncated=truncated)


class LuceniAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or SITE)

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_sources(board_url)

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified municipal planning feed; official urbanismo page lists services and forms")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No public register of granted licences verified")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
