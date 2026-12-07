"""Capture Sacedón's official historical notice archive and active Gestiona board."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://sacedon.es/tablon-de-anuncios/"
BOARD_URL = "https://sacedon.sedelectronica.es/board/"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
DATE_RE = re.compile(r"Publicado(?: originalmente)? el\s+(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})", re.I)
MAX_ARCHIVE_PAGES = 100


def _iso_date(text: str) -> str | None:
    match = DATE_RE.search(text)
    if not match:
        return None
    day, month, year = match.groups()
    month_num = MONTHS.get(unicodedata.normalize("NFD", month.lower()).encode("ascii", "ignore").decode())
    if not month_num:
        return None
    try:
        return date(int(year), month_num, int(day)).isoformat()
    except ValueError:
        return None


def _stable_id(record: dict[str, Any]) -> str:
    title = " ".join(str(record.get("titulo") or "").casefold().split())
    identity = "|".join((title, str(record.get("fecha_publicacion") or ""), str(record.get("url") or "")))
    return "sacedon-notice-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]


def parse_archive_page(page_html: str, page_url: str = ARCHIVE_URL) -> tuple[list[dict[str, Any]], list[str]]:
    """Return all notice rows and official archive-page links from one HTML page."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows: list[dict[str, Any]] = []
    for item in soup.select("li.tablon__anuncio"):
        title_link = item.select_one(".tablon__titulo a[href]")
        if title_link is None:
            continue
        title = title_link.get_text(" ", strip=True)
        item_url = urljoin(page_url, title_link["href"])
        if urlparse(item_url).hostname != "sacedon.es":
            continue
        item_text = item.get_text(" ", strip=True)
        attachments = []
        for link in item.select(".tablon__documento a[href]"):
            target = urljoin(page_url, link["href"])
            if urlparse(target).scheme in ("http", "https"):
                attachments.append({"titulo": link.get_text(" ", strip=True), "url": target})
        original_category = next((x.get_text(" ", strip=True) for x in item.select("[class*='categoria']") if x.get_text(strip=True)), None)
        row: dict[str, Any] = {
            "fuente_portal": "archivo_municipal_sacedon",
            "fuente_url": item_url,
            "url": item_url,
            "titulo": title,
            "fecha_publicacion": _iso_date(item_text),
            "adjuntos": attachments,
        }
        if original_category:
            row["categoria"] = original_category
        if attachments:
            row["url_documento"] = attachments[0]["url"]
        row["id"] = _stable_id(row)
        rows.append(row)

    page_links = []
    for link in soup.select(".pagination a[href], .nav-links a[href], a.page-numbers[href]"):
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if parsed.scheme in ("http", "https") and parsed.hostname == "sacedon.es" and parsed.path.startswith("/tablon-de-anuncios/"):
            page_links.append(target)
    return rows, page_links


def _fetch_archive(
    session: Any,
    *,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> tuple[list[dict[str, Any]], int, bool]:
    pending = [ARCHIVE_URL]
    visited: set[str] = set()
    records: dict[str, dict[str, Any]] = {}
    truncated = False
    while pending and len(visited) < max_pages:
        url = pending.pop(0)
        if url in visited:
            continue
        visited.add(url)
        response = session.get(url, timeout=30, headers={"User-Agent": "homes-municipio-sacedon/1.0"})
        response.raise_for_status()
        page_rows, links = parse_archive_page(response.text, response.url)
        if not page_rows and not BeautifulSoup(response.text, "html.parser").select_one(".tablon, .pagination"):
            raise ValueError(f"Respuesta sin archivo municipal verificable: {response.url}")
        for row in page_rows:
            records.setdefault(row["id"], row)
        for link in links:
            if link not in visited and link not in pending:
                pending.append(link)
    if pending:
        truncated = True
    return list(records.values()), len(visited), truncated


def _dedupe_union(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge duplicate listings by explicit title/date while preserving richer metadata."""
    combined: dict[tuple[str, str, str], dict[str, Any]] = {}
    for record in records:
        title = " ".join(str(record.get("titulo") or "").casefold().split())
        if record.get("fecha_publicacion"):
            key = (title, str(record["fecha_publicacion"]), "")
        else:
            key = (title, "", str(record.get("url") or ""))
        if key not in combined:
            combined[key] = record
            continue
        existing = combined[key]
        for name, value in record.items():
            if value not in (None, "", [], {}) and existing.get(name) in (None, "", [], {}):
                existing[name] = value
        if record.get("fuente_portal") == "gestiona":
            existing["fuente_url"] = record.get("url") or existing.get("fuente_url")
        existing["id"] = _stable_id(existing)
    return list(combined.values())


class SacedonAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sacedon.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        archive_rows: list[dict[str, Any]] = []
        board_rows: list[dict[str, Any]] = []
        pages = 0
        truncated = False
        failures = []
        try:
            archive_rows, pages, archive_truncated = _fetch_archive(requests.Session())
            truncated |= archive_truncated
        except Exception as exc:  # Keep recoverable records from other official source.
            truncated = True
            failures.append(f"archivo {type(exc).__name__}: {exc}")
        try:
            board = read_board(board_url or BOARD_URL)
            board_rows = board.anuncios
            truncated |= board.truncated
        except Exception as exc:
            truncated = True
            failures.append(f"Gestiona {type(exc).__name__}: {exc}")
        if failures and not archive_rows and not board_rows:
            raise RuntimeError("; ".join(failures))
        for row in board_rows:
            row["fuente_portal"] = "gestiona"
            row["fuente_url"] = row.get("url") or board_url or BOARD_URL
            row["id"] = _stable_id(row)
        rows = _dedupe_union(archive_rows + board_rows)
        self.last_capture = {"archive_pages": pages, "archive_rows": len(archive_rows), "board_rows": len(board_rows), "failures": failures}
        return BoardResult(board_url=board_url or BOARD_URL, anuncios=rows, clicks=pages + (board.clicks if 'board' in locals() else 0), truncated=truncated)

    def _disabled(self, output: Path, reason: str) -> dict[str, Any]:
        Path(output).parent.mkdir(parents=True, exist_ok=True)
        Path(output).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public municipal licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified municipal planning feed; notices remain in the all-subject announcement capture")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
