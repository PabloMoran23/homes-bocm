"""Read Voto's municipal announcement archive and its Gestiona notice board."""
from __future__ import annotations

import html
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://ayuntamiento-voto.com/category/tablon-de-anuncios/"
API_URL = "https://ayuntamiento-voto.com/wp-json/wp/v2/posts"
GESTIONA_URL = "https://ayuntamiento-voto.sedelectronica.es/board/"
CATEGORY_ID = 10
PLANNING_CATEGORY_ID = 13
MAX_PAGES = 100
USER_AGENT = "homes-municipio-voto/1.0 (public municipal archive reader)"


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.parts.append(data.strip())


def _plain(fragment: str) -> str:
    parser = _Text()
    parser.feed(fragment or "")
    return re.sub(r"\s+", " ", html.unescape(" ".join(parser.parts))).strip()


def _links(fragment: str) -> list[dict[str, str]]:
    from html.parser import HTMLParser

    class LinkParser(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.links: list[dict[str, str]] = []
            self.current: dict[str, str] | None = None

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            if tag == "a":
                values = dict(attrs)
                href = values.get("href")
                if href and not href.startswith(("#", "mailto:", "javascript:")):
                    self.current = {"url": href, "titulo": ""}

        def handle_data(self, data: str) -> None:
            if self.current and data.strip():
                self.current["titulo"] += (" " if self.current["titulo"] else "") + data.strip()

        def handle_endtag(self, tag: str) -> None:
            if tag == "a" and self.current:
                self.links.append(self.current)
                self.current = None

    parser = LinkParser()
    parser.feed(fragment or "")
    unique: dict[str, dict[str, str]] = {}
    for link in parser.links:
        unique.setdefault(link["url"], link)
    return list(unique.values())


def parse_wp_posts(posts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert official WordPress records without subject/date filtering."""
    records: list[dict[str, Any]] = []
    for post in posts:
        post_id = post.get("id")
        title = _plain((post.get("title") or {}).get("rendered", ""))
        permalink = str(post.get("link") or "")
        if not post_id or not title or not permalink.startswith("https://"):
            continue
        content = (post.get("content") or {}).get("rendered", "")
        excerpt = (post.get("excerpt") or {}).get("rendered", "")
        embedded_terms = (post.get("_embedded") or {}).get("wp:term") or []
        categories = [
            term.get("name", "")
            for group in embedded_terms
            for term in group
            if term.get("taxonomy") == "category" and term.get("name")
        ]
        published = str(post.get("date", ""))[:10]
        try:
            published = date.fromisoformat(published).isoformat()
        except ValueError:
            published = None
        description = _plain(content) or _plain(excerpt)
        records.append({
            "id": f"voto-wp-{post_id}",
            "fuente": "web_municipal_tablon",
            "fuente_url": ARCHIVE_URL,
            "url": permalink,
            "titulo": title,
            "fecha_publicacion": published,
            "categoria": " | ".join(categories) or "Tablón de anuncios",
            "descripcion": description,
            "adjuntos": [
                {"url": urljoin(permalink, link["url"]), "titulo": link["titulo"]}
                for link in _links(content)
            ],
            "documento_id": str(post_id),
        })
    return records


def read_wordpress_archive(
    *,
    fetch_json: Callable[[str], tuple[list[dict[str, Any]], int | None]] | None = None,
    max_pages: int = MAX_PAGES,
) -> BoardResult:
    """Read every page in the dedicated archive, honoring WP's page count."""
    if fetch_json is None:
        def fetch_json(url: str) -> tuple[list[dict[str, Any]], int | None]:
            request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urlopen(request, timeout=30) as response:
                payload = json.loads(response.read(5_000_001).decode("utf-8"))
                if not isinstance(payload, list):
                    raise ValueError("WordPress API returned a non-list response")
                total = response.headers.get("X-WP-TotalPages")
                return payload, int(total) if total and total.isdigit() else None

    rows: dict[str, dict[str, Any]] = {}
    page = 1
    total_pages: int | None = None
    truncated = False
    visited: set[str] = set()
    seen_page_ids: set[tuple[str, ...]] = set()
    while page <= max_pages:
        query = urlencode({"categories": CATEGORY_ID, "per_page": 100, "page": page, "_embed": "1"})
        url = f"{API_URL}?{query}"
        if url in visited:
            truncated = True
            break
        visited.add(url)
        try:
            payload, reported_pages = fetch_json(url)
        except (OSError, ValueError, HTTPError, URLError, json.JSONDecodeError):
            truncated = True
            break
        if total_pages is None:
            total_pages = reported_pages
        if reported_pages is None:
            truncated = True
            break
        page_ids = tuple(str(record.get("id", "")) for record in payload)
        if page_ids and page_ids in seen_page_ids:
            truncated = True
            break
        if page_ids:
            seen_page_ids.add(page_ids)
        if not payload and page < reported_pages:
            truncated = True
            break
        for record in parse_wp_posts(payload):
            rows.setdefault(record["id"], record)
        if page >= total_pages:
            break
        page += 1
    if total_pages is not None and (page < total_pages or total_pages > max_pages):
        truncated = True
    return BoardResult(ARCHIVE_URL, list(rows.values()), max(0, len(visited) - 1), truncated)


def parse_planning_posts(posts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert the municipality's dedicated Normativa category to projects."""
    rows: list[dict[str, Any]] = []
    for post in posts:
        post_id = post.get("id")
        title = _plain((post.get("title") or {}).get("rendered", ""))
        page_url = str(post.get("link") or "")
        if not post_id or not title or not page_url.startswith("https://"):
            continue
        content = (post.get("content") or {}).get("rendered", "")
        docs = [
            {"titulo": link["titulo"], "url": urljoin(page_url, link["url"])}
            for link in _links(content)
        ]
        published = str(post.get("date", ""))[:10]
        try:
            published = date.fromisoformat(published).isoformat()
        except ValueError:
            published = None
        rows.append({
            "id": f"voto-proy-wp-{post_id}",
            "municipio": "Voto",
            "codigo_ine": "39102",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fase": None,
            "fecha": None,
            "fecha_publicacion": published,
            "url": page_url,
            "url_documento": docs[0]["url"] if docs else None,
            "documentos": docs,
            "source": "ayuntamiento",
            "origen": "normativa_urbana_municipal",
            "descripcion": _plain((post.get("excerpt") or {}).get("rendered", "")),
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El archivo municipal no aporta geometría verificada para estos documentos",
        })
    return rows


def fetch_wp_posts(category_id: int) -> list[dict[str, Any]]:
    """Fetch every page for a WordPress category or fail instead of truncating."""
    def fetch(url: str) -> tuple[list[dict[str, Any]], int | None]:
        request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        with urlopen(request, timeout=30) as response:
            payload = json.loads(response.read(5_000_001).decode("utf-8"))
            if not isinstance(payload, list):
                raise ValueError("WordPress API returned a non-list response")
            total = response.headers.get("X-WP-TotalPages")
            return payload, int(total) if total and total.isdigit() else None

    out: list[dict[str, Any]] = []
    total_pages = None
    page = 1
    while page <= MAX_PAGES:
        query = urlencode({"categories": category_id, "per_page": 100, "page": page, "_embed": "1"})
        payload, reported = fetch(f"{API_URL}?{query}")
        if reported is None:
            raise ValueError("WordPress category response omitted X-WP-TotalPages")
        if total_pages is None:
            total_pages = reported
        out.extend(payload)
        if page >= total_pages:
            return out
        page += 1
    raise ValueError("WordPress category exceeded the page safety limit")


class VotoAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union municipal archive + dedicated official Gestiona mirror."""
        primary = read_wordpress_archive()
        rows = {record["id"]: record for record in primary.anuncios}
        truncated = primary.truncated
        clicks = primary.clicks
        # The sede exposes the current board (including a verifiable empty state).
        # Preserve its gap in state if it is temporarily unavailable.
        try:
            board = read_board(GESTIONA_URL, delay_s=0.0)
            clicks += board.clicks
            truncated = truncated or board.truncated
            for record in board.anuncios:
                rows.setdefault(record["id"], record)
        except Exception:  # noqa: BLE001 - keep the accessible archive and flag the gap
            truncated = True
        return BoardResult(board_url, list(rows.values()), clicks, truncated)

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public municipal licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = parse_planning_posts(fetch_wp_posts(PLANNING_CATEGORY_ID))
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": "https://ayuntamiento-voto.com/category/normativa/", "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
