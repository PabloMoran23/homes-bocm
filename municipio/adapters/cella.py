"""Cella's public municipal notice sources.

The main electronic notice board is Gestiona and is read with the shared
``municipio.gestiona_board`` reader. Cella's official website also exposes a
paginated ``Bandos`` archive; this adapter adds that archive to the board rows.
"""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SITE = "https://www.cella.es"
BANDOS_API = f"{SITE}/wp-json/wp/v2/posts"
BANDOS_CATEGORY_ID = 60
USER_AGENT = "homes-municipio-anuncios/1.0"


def _plain(value: str) -> str:
    return " ".join(BeautifulSoup(unescape(value or ""), "html.parser").get_text(" ", strip=True).split())


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return None


def _attachments(content_html: str, post_url: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(content_html or "", "html.parser")
    found: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        url = urljoin(post_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"}:
            continue
        if not re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods|jpg|jpeg|png)(?:$|\?)", parsed.path, re.I):
            continue
        found.setdefault(url, {"titulo": anchor.get_text(" ", strip=True) or parsed.path.rsplit("/", 1)[-1], "url": url})
    return list(found.values())


def parse_bandos_post(post: dict[str, Any]) -> dict[str, Any] | None:
    """Normalize one WordPress item without deciding whether its topic matters."""
    raw_url = str(post.get("link") or "")
    parsed = urlparse(raw_url)
    if parsed.scheme not in {"http", "https"} or parsed.hostname != "www.cella.es":
        return None
    title = _plain((post.get("title") or {}).get("rendered", ""))
    if not title:
        return None
    content_html = (post.get("content") or {}).get("rendered", "")
    identity = hashlib.sha256(raw_url.split("#", 1)[0].encode("utf-8")).hexdigest()[:24]
    date = _iso(post.get("date") or post.get("date_gmt"))
    return {
        "id": f"cella-bandos-{identity}",
        "fuente": "web_municipal_bandos",
        "fuente_original": "archivo_bandos_municipal",
        "sede": "www.cella.es",
        "url": raw_url,
        "titulo": title,
        "fecha_publicacion": date,
        "categoria": "Bandos",
        "descripcion": _plain(content_html),
        "adjuntos": _attachments(content_html, raw_url),
    }


def read_bandos_archive(
    *,
    fetch_json: Callable[[int], tuple[list[dict[str, Any]], int | None]] | None = None,
    max_pages: int = 100,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read every page in the official Bandos category archive.

    Returns ``(rows, pages_visited, truncated)``. The REST API supplies the
    total page count; repeated pages, a request failure, or a safety cap mark a
    partial result rather than silently reporting completeness.
    """
    if fetch_json is None:
        def fetch_json(page: int) -> tuple[list[dict[str, Any]], int | None]:
            response = requests.get(
                BANDOS_API,
                params={"categories": BANDOS_CATEGORY_ID, "per_page": 100, "page": page},
                timeout=30,
                headers={"User-Agent": USER_AGENT},
            )
            response.raise_for_status()
            total = response.headers.get("X-WP-TotalPages")
            return response.json(), int(total) if total and total.isdigit() else None

    records: dict[str, dict[str, Any]] = {}
    seen_page_signatures: set[tuple[str, ...]] = set()
    pages_visited = 0
    total_pages: int | None = None
    truncated = False
    page = 1
    while page <= max_pages and (total_pages is None or page <= total_pages):
        try:
            posts, announced_total = fetch_json(page)
        except Exception:
            truncated = True
            break
        pages_visited += 1
        if announced_total is not None:
            total_pages = announced_total
        if not posts:
            if total_pages is not None and page <= total_pages:
                truncated = True
            break
        signature = tuple(str(post.get("link") or post.get("id") or "") for post in posts)
        if signature in seen_page_signatures:
            truncated = True
            break
        seen_page_signatures.add(signature)
        for post in posts:
            record = parse_bandos_post(post)
            if record:
                records.setdefault(record["id"], record)
        if total_pages is None:
            # Without pagination metadata, a short page is the only explicit end marker.
            if len(posts) < 100:
                break
        page += 1
    if total_pages is not None and pages_visited < total_pages and not truncated:
        truncated = True
    elif page > max_pages and total_pages is not None and total_pages >= page:
        truncated = True
    return list(records.values()), pages_visited, truncated


def _deduplicate(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for row in rows:
        key = str(row.get("url") or row.get("id"))
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out


class CellaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for Cella; the shared runner uses this reader for the source union."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: list[dict[str, Any]] = []
        pages = 0
        truncated = False
        errors: list[str] = []
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
            rows.extend({**row, "fuente_original": "tablon_gestiona"} for row in board.anuncios)
            pages += board.clicks
            truncated |= board.truncated
        except Exception as exc:  # Keep successful official sources if one is temporarily unavailable.
            errors.append(f"Gestiona: {type(exc).__name__}: {exc}")
            truncated = True
        try:
            archive, archive_pages, archive_truncated = read_bandos_archive()
            rows.extend(archive)
            pages += max(0, archive_pages - 1)
            truncated |= archive_truncated
        except Exception as exc:  # Defensive: read_bandos_archive normally returns partial status.
            errors.append(f"Bandos: {type(exc).__name__}: {exc}")
            truncated = True
        if errors and not rows:
            raise RuntimeError("; ".join(errors))
        return BoardResult(board_url=board_url, anuncios=_deduplicate(rows), clicks=pages, truncated=truncated)

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified current planning project inventory")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
