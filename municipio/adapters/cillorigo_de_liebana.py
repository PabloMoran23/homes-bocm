"""Public municipal publications and planning reference for Cillorigo de Liébana."""

from __future__ import annotations

import html
import json
import re
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


MUNICIPAL_SITE = "https://ayuntamientocillorigo.org"
WORDPRESS_API = f"{MUNICIPAL_SITE}/wp-json/wp/v2/posts"
GESTIONA_BOARD = "https://cillorigodeliebana.sedelectronica.es/board/"
AUCAN_URL = "https://aplicacionesweb.cantabria.es/aucan/public/home"
MAX_ARCHIVE_PAGES = 100
_ATTACHMENT = re.compile(r"\.(?:pdf|docx?|xlsx?|odt|ods|zip|jpg|jpeg|png)(?:$|[?#])", re.I)


def _plain(value: str) -> str:
    return " ".join(BeautifulSoup(html.unescape(value or ""), "html.parser").get_text(" ").split())


def _category_names(post: dict[str, Any]) -> list[str]:
    embedded = post.get("_embedded", {}).get("wp:term", [])
    return [str(term.get("name", "")) for group in embedded for term in group
            if term.get("taxonomy") == "category" and term.get("name")]


def parse_wordpress_posts(posts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert official WordPress posts into unfiltered notice-like records."""
    records: list[dict[str, Any]] = []
    for post in posts:
        post_id = post.get("id")
        permalink = str(post.get("link") or "")
        if post_id is None or urlparse(permalink).scheme not in {"http", "https"}:
            continue
        published = str(post.get("date") or "")
        try:
            published = datetime.fromisoformat(published.replace("Z", "+00:00")).date().isoformat()
        except ValueError:
            published = ""
        content = post.get("content", {}).get("rendered", "")
        soup = BeautifulSoup(content, "html.parser")
        attachments: dict[str, dict[str, str]] = {}
        for anchor in soup.select("a[href]"):
            target = urljoin(permalink, anchor["href"])
            if _ATTACHMENT.search(target) or "/wp-content/uploads/" in urlparse(target).path:
                attachments.setdefault(target, {"titulo": anchor.get_text(" ", strip=True), "url": target})
        body = soup.get_text(" ", strip=True)
        expediente = re.search(r"\bexpediente\s*(?:n(?:ú|u)m(?:ero)?\.?\s*)?([\w./-]+)", body, re.I)
        item: dict[str, Any] = {
            "id": f"cillorigo-web-{post_id}",
            "origen_publicacion": "archivo_wordpress_municipal",
            "sede": "ayuntamientocillorigo.org",
            "documento_id": str(post_id),
            "url": permalink,
            "titulo": _plain(post.get("title", {}).get("rendered", "")),
            "descripcion": _plain(post.get("excerpt", {}).get("rendered", "")) or _plain(content),
            "categoria": ", ".join(_category_names(post)),
            "fecha_publicacion": published or None,
            "adjuntos": list(attachments.values()),
        }
        if expediente:
            item["expediente"] = expediente.group(1).rstrip(".,;")
        records.append(item)
    return records


def read_wordpress_archive(
    fetch_page: Callable[[int], tuple[list[dict[str, Any]], int]],
    *,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read all exposed archive pages; preserve partial rows on failed/capped paging."""
    by_id: dict[str, dict[str, Any]] = {}
    pages_visited = 0
    truncated = False
    try:
        posts, total_pages = fetch_page(1)
        pages_visited = 1
        for row in parse_wordpress_posts(posts):
            by_id.setdefault(row["id"], row)
        if total_pages < 1:
            total_pages = 1
        if total_pages > max_pages:
            total_pages = max_pages
            truncated = True
        for page in range(2, total_pages + 1):
            posts, _reported_pages = fetch_page(page)
            pages_visited += 1
            for row in parse_wordpress_posts(posts):
                by_id.setdefault(row["id"], row)
    except Exception:
        truncated = True
    return list(by_id.values()), pages_visited, truncated


def _fetch_json_page(page: int) -> tuple[list[dict[str, Any]], int]:
    query = urllib.parse.urlencode({"per_page": 100, "page": page, "_embed": "1"})
    request = urllib.request.Request(
        f"{WORDPRESS_API}?{query}",
        headers={"User-Agent": "homes-municipio-cillorigo/1.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=35) as response:
        data = json.loads(response.read().decode("utf-8"))
        total_pages = int(response.headers.get("X-WP-TotalPages", "1"))
    if not isinstance(data, list):
        raise ValueError("La API pública de WordPress no devolvió una lista de publicaciones")
    return data, total_pages


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> dict[str, Any]:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
    temp.replace(path)
    return {"status": "ok", "rows": len(records)}


class CillorigoDeLiebanaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the Gestiona board and all public municipal WordPress posts."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        notices: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        try:
            board = read_board(board_url)
            for row in board.anuncios:
                notices.setdefault(row["id"], row)
            clicks += board.clicks
            truncated = truncated or board.truncated
        except Exception:
            truncated = True

        archive, pages, archive_truncated = read_wordpress_archive(_fetch_json_page)
        for row in archive:
            notices.setdefault(row["id"], row)
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=clicks + pages,
                           truncated=truncated or archive_truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return write_jsonl(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # AUCAN officially exposes the municipality's Delimitación del Suelo Urbano
        # and its definitive approval documents. No date or geometry is asserted here.
        return write_jsonl(out_jsonl, [{
            "id": "cillorigo-aucan-dsu-vigente",
            "municipio": "Cillorigo de Liébana",
            "titulo": "Delimitación del Suelo Urbano de Cillorigo de Liébana",
            "tipo": "planeamiento_urbanistico",
            "url": AUCAN_URL,
            "source": "ayuntamiento",
            "origen": "AUCAN - Actual / Planeamiento General / Aprobación definitiva",
            "documentos": [
                {"titulo": "Archivo de Planeamiento Urbanístico de Cantabria (AUCAN)", "url": AUCAN_URL}
            ],
        }])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
