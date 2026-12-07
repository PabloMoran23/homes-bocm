"""Capture O Vicedo's official public notice board and municipal archives."""
from __future__ import annotations

import hashlib
import html
import json
import re
import time
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SITE = "https://concellodovicedo.org"
WP_API = SITE + "/wp-json/wp/v2"
WP_ARCHIVES = (
    ("avisos", 16, "Avisos", SITE + "/categoria/actualidade/avisos/"),
    ("taboleiro-de-anuncios", 254, "Taboleiro de anuncios", SITE + "/categoria/taboleiro-de-anuncios/"),
)
PER_PAGE = 100
MAX_PAGES_PER_ARCHIVE = 20
USER_AGENT = "homes-municipio-o-vicedo/1.0"


class _HTMLText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.links: list[dict[str, str]] = []
        self._link: dict[str, str] | None = None
        self._link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "a" and attributes.get("href"):
            self._link = {"url": html.unescape(attributes["href"] or "")}
            self._link_text = []
        if tag in {"br", "p", "div", "li", "tr", "h1", "h2", "h3"}:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)
        if self._link is not None:
            self._link_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._link is not None:
            self._link["titulo"] = " ".join("".join(self._link_text).split())
            self.links.append(self._link)
            self._link = None
            self._link_text = []
        if tag in {"p", "div", "li", "tr", "h1", "h2", "h3"}:
            self.parts.append(" ")


def _plain(value: str) -> str:
    parser = _HTMLText()
    parser.feed(value or "")
    return " ".join("".join(parser.parts).split())


def _attachments(content: str) -> list[dict[str, str]]:
    parser = _HTMLText()
    parser.feed(content or "")
    out: dict[str, dict[str, str]] = {}
    for link in parser.links:
        url = urljoin(SITE + "/", link["url"])
        path = urlparse(url).path.lower()
        if "/wp-content/uploads/" in path or re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods|jpg|jpeg|png)(?:$|\?)", path):
            out.setdefault(url, link)
    return list(out.values())


def _wp_record(post: dict[str, Any], archive: str, archive_title: str, archive_url: str) -> dict[str, Any]:
    post_id = str(post.get("id") or "")
    title = _plain((post.get("title") or {}).get("rendered", ""))
    source_url = str(post.get("link") or "")
    content = (post.get("content") or {}).get("rendered", "")
    published = str(post.get("date") or "")
    try:
        published = datetime.fromisoformat(published.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        published = None
    categories = [str(x) for x in post.get("categories", [])]
    terms = (post.get("_embedded") or {}).get("wp:term") or []
    category_names = [
        str(term.get("name"))
        for group in terms
        for term in group
        if term.get("taxonomy") == "category" and term.get("name")
    ]
    row: dict[str, Any] = {
        "id": f"o-vicedo-wp-{post_id}" if post_id else "o-vicedo-wp-" + hashlib.sha256(source_url.encode()).hexdigest()[:20],
        "fuente": "web_municipal",
        "fuente_original": "web_municipal",
        "sede": "concellodovicedo.org",
        "documento_id": post_id or None,
        "url": source_url,
        "source_url": archive_url,
        "titulo": title,
        "fecha_publicacion": published,
        "descripcion": _plain(content),
        "categoria": category_names or [archive_title],
        "categorias_originales": categories,
        "archivo_origen": archive,
        "adjuntos": _attachments(content),
    }
    return row


def parse_wordpress_posts(payload: str | bytes, archive: str, archive_title: str, archive_url: str) -> list[dict[str, Any]]:
    """Parse one official WordPress API page without subject filtering."""
    try:
        data = json.loads(payload)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid O Vicedo WordPress API JSON") from exc
    if not isinstance(data, list):
        raise ValueError("Unexpected O Vicedo WordPress API response")
    return [_wp_record(post, archive, archive_title, archive_url) for post in data if isinstance(post, dict)]


def _fetch(request: Request, timeout: float = 30) -> tuple[bytes, dict[str, str]]:
    with urlopen(request, timeout=timeout) as response:
        return response.read(8_000_001), dict(response.headers.items())


class OVicedoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://concellodovicedo.sedelectronica.es")
        self.fetch = (config or {}).get("fetch_json") or _fetch
        self.board_reader: Callable[..., BoardResult] = (config or {}).get("board_reader") or read_board

    def read_anuncios(self, board_url: str) -> BoardResult:
        evidence_dir = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None
        if evidence_dir:
            evidence_dir.mkdir(parents=True, exist_ok=True)
        board_evidence: list[dict[str, Any]] = []

        def board_fetch(request: Request) -> str:
            body, _headers = _fetch(request)
            text = body.decode("utf-8", "replace")
            if evidence_dir:
                n = len(board_evidence) + 1
                (evidence_dir / f"gestiona-page-{n:03}.html").write_text(text, encoding="utf-8")
            board_evidence.append({"url": request.full_url, "bytes": len(body)})
            return text

        # Always use the shared Gestiona reader for the live board.
        board = self.board_reader(board_url, delay_s=float(self.config.get("request_delay_s", 0.2)), fetch=board_fetch)
        records: dict[str, dict[str, Any]] = {row["id"]: dict(row) for row in board.anuncios}
        truncated = board.truncated
        api_pages_visited = 0
        feed_counts: dict[str, int] = {}
        failed_feeds: list[str] = []

        for archive, category_id, archive_title, archive_url in WP_ARCHIVES:
            page = 1
            total_pages: int | None = None
            seen_pages: set[tuple[str, ...]] = set()
            feed_counts[archive] = 0
            while page <= MAX_PAGES_PER_ARCHIVE and (total_pages is None or page <= total_pages):
                query = urlencode({"categories": category_id, "per_page": PER_PAGE, "page": page, "_embed": "1"})
                url = f"{WP_API}/posts?{query}"
                req = Request(url, headers={"User-Agent": self.config.get("user_agent", USER_AGENT), "Accept": "application/json"})
                try:
                    body, headers = self.fetch(req)
                except (HTTPError, URLError, OSError, TimeoutError):
                    truncated = True
                    failed_feeds.append(f"{archive}:page={page}")
                    break
                api_pages_visited += 1
                if evidence_dir:
                    (evidence_dir / f"wordpress-{archive}-page-{page:03}.json").write_bytes(body)
                try:
                    rows = parse_wordpress_posts(body, archive, archive_title, archive_url)
                except ValueError:
                    truncated = True
                    failed_feeds.append(f"{archive}:invalid-page={page}")
                    break
                page_ids = tuple(row["id"] for row in rows)
                if not rows:
                    if page == 1:
                        # Empty is complete only if the API confirms the archive is empty.
                        total = headers.get("X-WP-Total") or headers.get("x-wp-total")
                        if total not in {None, "0"}:
                            truncated = True
                            failed_feeds.append(f"{archive}:unexpected-empty-page")
                    break
                if page_ids in seen_pages:
                    truncated = True
                    failed_feeds.append(f"{archive}:repeated-page={page}")
                    break
                seen_pages.add(page_ids)
                feed_counts[archive] += len(rows)
                # De-duplicate duplicate posts across the two official archives.
                for row in rows:
                    old = records.get(row["id"])
                    if old:
                        sources = list(old.get("archivos_origen", []))
                        for item in (old.get("archivo_origen"), archive):
                            if item and item not in sources:
                                sources.append(item)
                        old["archivos_origen"] = sources
                        if not old.get("adjuntos") and row.get("adjuntos"):
                            old["adjuntos"] = row["adjuntos"]
                    else:
                        records[row["id"]] = row
                total_header = headers.get("X-WP-TotalPages") or headers.get("x-wp-totalpages")
                if total_header is not None:
                    try:
                        total_pages = int(total_header)
                    except ValueError:
                        truncated = True
                        failed_feeds.append(f"{archive}:invalid-page-count")
                        break
                elif len(rows) < PER_PAGE:
                    total_pages = page
                else:
                    # A full page without pagination metadata cannot prove the end.
                    truncated = True
                    failed_feeds.append(f"{archive}:missing-page-count")
                    break
                if page >= MAX_PAGES_PER_ARCHIVE and page < total_pages:
                    truncated = True
                    failed_feeds.append(f"{archive}:page-cap={MAX_PAGES_PER_ARCHIVE}")
                    break
                page += 1

        # Match exact title and documented date across Gestiona and the official
        # website mirror, retaining the richer Gestiona document identity.
        keys: dict[tuple[str, str | None], str] = {}
        for row_id, row in list(records.items()):
            if row.get("fuente") == "gestiona":
                key = (re.sub(r"\s+", " ", str(row.get("titulo", "")).casefold()).strip(), row.get("fecha_publicacion"))
                keys[key] = row_id
        for row_id, row in list(records.items()):
            if row.get("fuente") == "web_municipal":
                key = (re.sub(r"\s+", " ", str(row.get("titulo", "")).casefold()).strip(), row.get("fecha_publicacion"))
                board_id = keys.get(key)
                if board_id:
                    merged = records[board_id]
                    merged["mirror_url"] = row["url"]
                    merged["mirror_archives"] = row.get("archivos_origen", [row.get("archivo_origen")])
                    if row.get("adjuntos"):
                        merged["adjuntos"] = row["adjuntos"]
                    records.pop(row_id, None)

        self.last_capture = {
            "board_pages_visited": len(board_evidence),
            "wordpress_api_pages_visited": api_pages_visited,
            "wordpress_rows_by_archive": feed_counts,
            "failed_feeds": failed_feeds,
        }
        if evidence_dir:
            (evidence_dir / "capture_sources.json").write_text(
                json.dumps(self.last_capture | {"board_requests": board_evidence}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=board.clicks + api_pages_visited,
            truncated=truncated,
        )

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public planning project inventory")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
