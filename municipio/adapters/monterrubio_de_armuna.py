"""Read Monterrubio de Armuña's public notice sources and planning inventory.

Notice coverage combines the shared Gestiona board with the town's public
WordPress posts API and the Diputación's dedicated municipal announcements
view. All published WordPress posts are included without category filtering.
"""
from __future__ import annotations

import html
import json
import re
import http.cookiejar
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.error import URLError
from urllib.parse import urljoin
from urllib.request import HTTPCookieProcessor, Request, build_opener, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, parse_rows, read_board

WORDPRESS_API = "https://monterrubiodearmuna.es/wp-json/wp/v2/posts"
DIPUTACION_BOARD = (
    "https://www.lasalina.es/Aplicaciones/GestorInter.jsp?codmun=202&funcion=lstAnuncios"
    "&prestacion=anunciosayuntamientos"
)
USER_AGENT = "homes-municipio-monterrubio/1.0"
MAX_API_PAGES = 100


class _Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(html.unescape(href))

    def handle_data(self, data: str) -> None:
        if data.strip():
            self.parts.append(data.strip())


class _Anchors(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.active: tuple[str, list[str]] | None = None
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.active = (href, [])

    def handle_data(self, data: str) -> None:
        if self.active and data.strip():
            self.active[1].append(data.strip())

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.active:
            href, parts = self.active
            self.links.append((" ".join(parts), href))
            self.active = None


def _content(value: Any) -> tuple[str, list[str]]:
    parser = _Text()
    parser.feed(str(value or ""))
    text = re.sub(r"\s+", " ", " ".join(parser.parts)).strip()
    return text, list(dict.fromkeys(parser.links))


def _date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return None


def parse_wordpress_posts(posts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalize public WP REST posts; no subject or category filtering."""
    out: dict[str, dict[str, Any]] = {}
    for post in posts:
        post_id = post.get("id")
        if post_id is None:
            continue
        title, _ = _content((post.get("title") or {}).get("rendered"))
        description, attachments = _content((post.get("content") or {}).get("rendered"))
        embedded_terms = (post.get("_embedded") or {}).get("wp:term") or []
        categories = [
            term.get("name", "")
            for group in embedded_terms
            for term in group
            if term.get("taxonomy") == "category" and term.get("name")
        ]
        categories = list(dict.fromkeys(categories))
        post_url = str(post.get("link") or "")
        canonical_id = f"monterrubio-wp-post-{post_id}"
        out[canonical_id] = {
            "id": canonical_id,
            "fuente": "web_municipal",
            "sede": "monterrubiodearmuna.es",
            "documento_id": str(post_id),
            "url": post_url,
            "titulo": title,
            "fecha_publicacion": _date(post.get("date")),
            "categoria": ", ".join(categories) if categories else None,
            "descripcion": description or None,
            "adjuntos": [urljoin(post_url, link) for link in attachments],
        }
    return list(out.values())


def _get(url: str, timeout: float = 30) -> tuple[bytes, dict[str, str]]:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json,text/html,*/*"})
    with urlopen(req, timeout=timeout) as response:
        return response.read(8_000_001), {key.lower(): value for key, value in response.headers.items()}


def read_wordpress_posts(
    *, fetch: Callable[[str], tuple[bytes, dict[str, str]]] = _get,
    max_pages: int = MAX_API_PAGES,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Walk every page of the public, unfiltered WordPress posts collection."""
    posts: list[dict[str, Any]] = []
    seen: set[int] = set()
    page = 1
    truncated = False
    while page <= max_pages:
        url = f"{WORDPRESS_API}?per_page=100&page={page}&_embed=wp%3Aterm"
        try:
            body, headers = fetch(url)
            if len(body) > 8_000_000:
                truncated = True
                break
            payload = json.loads(body.decode("utf-8-sig"))
            if not isinstance(payload, list):
                truncated = True
                break
        except (OSError, URLError, ValueError, json.JSONDecodeError):
            truncated = True
            break
        new_count = 0
        for post in payload:
            if not isinstance(post, dict):
                continue
            post_id = post.get("id")
            if post_id is not None and int(post_id) not in seen:
                seen.add(int(post_id))
                posts.append(post)
                new_count += 1
        try:
            total_pages = int(headers.get("x-wp-totalpages", "1"))
        except ValueError:
            truncated = True
            break
        if page >= total_pages:
            return parse_wordpress_posts(posts), page, truncated
        if not payload or not new_count:
            truncated = True
            break
        page += 1
    if page > max_pages:
        truncated = True
    return parse_wordpress_posts(posts), min(page, max_pages), truncated


def _check_diputacion_empty(fetch: Callable[[str], tuple[bytes, dict[str, str]]]) -> bool:
    """Return true only when the dedicated provincial mirror confirms empty."""
    try:
        body, _ = fetch(DIPUTACION_BOARD)
    except (OSError, URLError):
        return False
    text, _ = _content(body.decode("ISO-8859-1", errors="replace"))
    normalized = text.casefold()
    return "anuncios del municipio" in normalized and "no se dispone de anuncios" in normalized


def read_public_archive() -> tuple[list[dict[str, Any]], bool]:
    """Follow the advertised Gestiona archive link using a public cookie session."""
    opener = build_opener(HTTPCookieProcessor(http.cookiejar.CookieJar()))
    try:
        request = Request("https://monterrubiodearmuna.sedelectronica.es/info.0", headers={"User-Agent": USER_AGENT})
        with opener.open(request, timeout=30) as response:
            home = response.read(8_000_001).decode("utf-8", errors="replace")
        anchors = _Anchors()
        anchors.feed(home)
        archive_href = next((href for label, href in anchors.links if label.strip().casefold() == "archivo"), None)
        if not archive_href:
            # No advertised public archive was found in the municipal entry page.
            return [], False
        archive_url = urljoin("https://monterrubiodearmuna.sedelectronica.es/info.0", archive_href)
        with opener.open(Request(archive_url, headers={"User-Agent": USER_AGENT}), timeout=30) as response:
            body = response.read(8_000_001).decode("utf-8", errors="replace")
        normalized = re.sub(r"\s+", " ", body).casefold()
        if "es necesario identificarse" in normalized or "identificación electrónica" in normalized:
            return [], True
        archive_rows = parse_rows(body, "https://monterrubiodearmuna.sedelectronica.es/board/")
        if archive_rows:
            return archive_rows, False
        # A non-login page without recognizable list or explicit empty state is
        # a coverage gap, not proof that the archive has no notices.
        if "no se han encontrado elementos" in normalized or "no hay anuncios" in normalized:
            return [], False
        return [], True
    except (OSError, URLError, UnicodeError):
        return [], True


class MonterrubioDeArmunaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://monterrubiodearmuna.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona retains its session-aware Wicket pagination through the common reader.
        results = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        posts, pages, wp_truncated = read_wordpress_posts()
        archive_rows, archive_truncated = read_public_archive()
        combined: dict[str, dict[str, Any]] = {row["id"]: row for row in results.anuncios}
        combined.update({row["id"]: row for row in archive_rows})
        combined.update({row["id"]: row for row in posts})
        mirror_complete = _check_diputacion_empty(_get)
        return BoardResult(
            board_url=board_url,
            anuncios=list(combined.values()),
            clicks=results.clicks + max(0, pages - 1),
            truncated=results.truncated or wp_truncated or archive_truncated or not mirror_complete,
        )

    # There is no reliable live municipal planning feed: the public urbanism
    # page is a static document list without source document links or dates.
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable live planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
