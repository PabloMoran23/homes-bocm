"""A Capela municipal notices: official Gestiona board and municipal archives."""
from __future__ import annotations

import hashlib
import html
import json
import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://concellodacapela.sedelectronica.gal/board/"
WP_POSTS = "https://concellodacapela.es/wp-json/wp/v2/posts"
USER_AGENT = "homes-municipio-acapela/1.0"

# Dedicated municipal publication archives. Each archive is read in full; the
# category IDs only identify the source archives and do not filter records.
ARCHIVES = (
    (95, "Bandos municipais", "https://concellodacapela.es/categoria/bandos-municipais/"),
    (98, "Consulta pública", "https://concellodacapela.es/categoria/consulta-publica/"),
    (96, "Contratación", "https://concellodacapela.es/categoria/contratacion/"),
    (91, "Convocatorias, axudas e subvencións", "https://concellodacapela.es/categoria/convocatorias-axudas-e-subvencions/"),
)
MAX_ARCHIVE_PAGES = 100


class _HTMLDetails(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self.attachments: list[str] = []

    def handle_data(self, data: str) -> None:
        self.text.append(data)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            href = dict(attrs).get("href") or ""
            if href.startswith(("http://", "https://")):
                self.attachments.append(href)


def _plain(value: str) -> str:
    parser = _HTMLDetails()
    parser.feed(value or "")
    return re.sub(r"\s+", " ", html.unescape(" ".join(parser.text))).strip()


def _post_record(post: dict[str, Any], category: str) -> dict[str, Any]:
    post_id = str(post.get("id") or "")
    link = str(post.get("link") or "")
    title = _plain(str((post.get("title") or {}).get("rendered") or ""))
    content_html = str((post.get("content") or {}).get("rendered") or "")
    details = _HTMLDetails()
    details.feed(content_html)
    description = re.sub(r"\s+", " ", html.unescape(" ".join(details.text))).strip()
    excerpt = _plain(str((post.get("excerpt") or {}).get("rendered") or ""))
    date_value = str(post.get("date") or "")
    published = date_value[:10] if re.match(r"^\d{4}-\d{2}-\d{2}(?:T|$)", date_value) else None
    embedded_terms = (post.get("_embedded") or {}).get("wp:term") or []
    original_categories = list(dict.fromkeys(
        str(term.get("name"))
        for group in embedded_terms
        for term in (group if isinstance(group, list) else [])
        if isinstance(term, dict) and term.get("taxonomy") == "category" and term.get("name")
    ))
    identity = post_id or link
    if not identity:
        identity = hashlib.sha256(f"{category}|{title}".encode()).hexdigest()
    return {
        "id": f"acapela-web-{identity}",
        "fuente": "web_municipal",
        "sede": "concellodacapela.es",
        "documento_id": post_id or None,
        "url": link,
        "titulo": title,
        "fecha_publicacion": published,
        "categoria": category,
        "categorias_originales": original_categories or [category],
        "descripcion": description or excerpt or None,
        "procedimiento": None,
        "adjuntos": list(dict.fromkeys(details.attachments)),
    }


class ACapelaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter that unions the complete municipal notice board and archives."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://concellodacapela.es")

    def _get_json(self, url: str) -> tuple[Any, dict[str, str]]:
        request = urllib.request.Request(url, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urllib.request.urlopen(request, timeout=40) as response:
            payload = response.read(4_000_001)
            if len(payload) > 4_000_000:
                raise ValueError("A Capela publication response exceeds 4 MB")
            return json.loads(payload.decode(response.headers.get_content_charset() or "utf-8")), dict(response.headers.items())

    def read_anuncios(self, board_url: str) -> BoardResult:
        try:
            board = read_board(board_url)
            records = list(board.anuncios)
            clicks = board.clicks
            truncated = board.truncated
        except Exception:
            # Continue the official website archives so a partial capture remains
            # useful, while preserving the unavailable-board gap in the result.
            records, clicks, truncated = [], 0, True

        by_id = {str(row.get("id")): row for row in records if row.get("id")}
        for category_id, category, _archive_url in ARCHIVES:
            page = 1
            page_count: int | None = None
            while page <= MAX_ARCHIVE_PAGES:
                query = urllib.parse.urlencode({"categories": category_id, "per_page": 100, "page": page, "_embed": "wp:term"})
                url = f"{WP_POSTS}?{query}"
                try:
                    posts, headers = self._get_json(url)
                    clicks += 1
                    if not isinstance(posts, list):
                        raise ValueError("WordPress posts response is not a list")
                    if page_count is None:
                        try:
                            page_count = int(next(v for k, v in headers.items() if k.lower() == "x-wp-totalpages"))
                        except (StopIteration, ValueError):
                            raise ValueError("WordPress archive omitted X-WP-TotalPages")
                        if page_count < 1:
                            page_count = 1
                    for post in posts:
                        record = _post_record(post, category)
                        if record["id"]:
                            by_id.setdefault(record["id"], record)
                except Exception:
                    truncated = True
                    break
                if page >= page_count:
                    break
                page += 1
            if page_count is not None and page_count > MAX_ARCHIVE_PAGES:
                truncated = True

        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified complete public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable municipal planning case feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
