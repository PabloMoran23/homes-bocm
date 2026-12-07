"""Official notice capture for Villalba de los Barros.

The current Gestiona board is read with the shared reader. The municipality's
officially linked BandoMovil information channel exposes an additional public
archive, paginated in batches of 25; it is included as a dedicated municipal
publication mirror.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


SLUG = "villalbadelosbarros"
BOARD_URL = "https://villalbadelosbarros.sedelectronica.es/board/"
BANDOMOVIL_URL = "https://www.bandomovil.com/villalbadelosbarros"
BANDOMOVIL_ARCHIVE = "https://www.bandomovil.com/web.php?municipio=villalbadelosbarros&pag={page}"
USER_AGENT = "homes-municipio-villalba-de-los-barros/1.0"
MAX_ARCHIVE_PAGES = 30
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
DATE_RE = re.compile(r"^\s*(\d{1,2})-([A-Za-zÁÉÍÓÚáéíóúñÑ]+)-(\d{4})(?:\s+(\d{1,2}):(\d{2}))?\s*$")
TAG_RE = re.compile(r"[^a-z0-9]+")


def _iso_date(raw: str | None) -> str | None:
    if not raw:
        return None
    match = DATE_RE.match(raw)
    if not match:
        return None
    day, month_name, year, *_ = match.groups()
    month = MONTHS.get(unicodedata.normalize("NFD", month_name).encode("ascii", "ignore").decode().lower())
    if month is None:
        return None
    try:
        return date(int(year), month, int(day)).isoformat()
    except ValueError:
        return None


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_bandomovil_page(page_html: str, page_url: str) -> list[dict]:
    """Parse all archive cards without filtering by category or subject."""
    soup = BeautifulSoup(page_html, "html.parser")
    # Some archive entries wrap the card in a link whose content includes
    # unescaped HTML. Parsing the parent anchor as a tree can mis-nest later
    # cards, so bind source IDs from the original markup in card order.
    source_ids = re.findall(
        r'<a\s+href=["\']/' + re.escape(SLUG) + r'/(\d+)/(\d+)["\'][^>]*>\s*<div\s+class=["\']post["\']',
        page_html,
        re.I,
    )
    rows = []
    for index, card in enumerate(soup.select(".post")):
        if index >= len(source_ids):
            continue
        post_id = source_ids[index][0]
        title_el = card.select_one(".post-category h3")
        date_el = card.select_one(".post-publication")
        category_el = card.select_one(".badge")
        body_el = card.select_one(".comunicadobody")
        title = _clean(title_el.get_text(" ", strip=True)) if title_el else ""
        if not title:
            continue
        description = _clean(body_el.get_text(" ", strip=True)) if body_el else ""
        attachments = []
        if body_el:
            for anchor in body_el.select("a[href]"):
                attachment_url = urljoin(page_url, anchor["href"])
                if anchor["href"] != "#" and urlparse(attachment_url).scheme in {"http", "https"}:
                    attachments.append({"titulo": _clean(anchor.get_text(" ", strip=True)), "url": attachment_url})
            for image in body_el.select("img[src]"):
                image_url = urljoin(page_url, image["src"])
                if urlparse(image_url).scheme in {"http", "https"}:
                    attachments.append({"titulo": _clean(image.get("alt", "")), "url": image_url})
        canonical_url = f"https://www.bandomovil.com/{SLUG}/{post_id}/0"
        rows.append({
            "id": f"bandomovil-{SLUG}-{post_id}",
            "fuente": "bandomovil",
            "sede": "www.bandomovil.com",
            "documento_id": post_id,
            "url": canonical_url,
            "titulo": title,
            "fecha_publicacion": _iso_date(date_el.get_text(" ", strip=True) if date_el else None),
            "categoria": _clean(category_el.get_text(" ", strip=True)) if category_el else None,
            "descripcion": description or None,
            "adjuntos": attachments,
        })
    return rows


def read_bandomovil_archive(
    fetch_page: Callable[[str], str], *, max_pages: int = MAX_ARCHIVE_PAGES,
) -> tuple[list[dict], int, bool]:
    """Read archive page 1 (the public channel) onward until the empty page."""
    by_id: dict[str, dict] = {}
    visited: set[str] = set()
    truncated = False
    page_number = 1
    pages = 0
    while page_number <= max_pages:
        url = BANDOMOVIL_URL if page_number == 1 else BANDOMOVIL_ARCHIVE.format(page=page_number)
        if url in visited:
            truncated = True
            break
        visited.add(url)
        try:
            body = fetch_page(url)
        except Exception:
            truncated = True
            break
        pages += 1
        soup = BeautifulSoup(body, "html.parser")
        # A recognized archive page with no cards is the site's end marker.
        if not soup.select_one(".post-list"):
            truncated = True
            break
        rows = parse_bandomovil_page(body, url)
        if len(rows) != len(soup.select(".post")):
            truncated = True
        for row in rows:
            by_id.setdefault(row["id"], row)
        if not rows:
            break
        page_number += 1
    else:
        truncated = True
    return list(by_id.values()), pages, truncated


def _dedupe_rows(rows: list[dict]) -> list[dict]:
    """Collapse exact title/date duplicates across the board and its mirror."""
    result: list[dict] = []
    by_id: dict[str, dict] = {}
    by_title_date: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        title_key = TAG_RE.sub(" ", unicodedata.normalize("NFD", row.get("titulo", "")).encode("ascii", "ignore").decode().lower()).strip()
        key = (title_key, row.get("fecha_publicacion") or "")
        if row["id"] in by_id:
            continue
        existing = next((candidate for candidate in by_title_date.get(key, [])
                         if candidate.get("fuente") != row.get("fuente") and title_key), None)
        if existing is None:
            result.append(row)
            by_id[row["id"]] = row
            by_title_date.setdefault(key, []).append(row)
            continue
        if row.get("adjuntos"):
            existing["adjuntos"] = list({a["url"]: a for a in existing.get("adjuntos", []) + row["adjuntos"]}.values())
        if not existing.get("descripcion") and row.get("descripcion"):
            existing["descripcion"] = row["descripcion"]
        if not existing.get("categoria") and row.get("categoria"):
            existing["categoria"] = row["categoria"]
    return result


class VillalbaDeLosBarrosAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        truncated = False
        clicks = 0
        rows: list[dict] = []
        try:
            board = read_board(board_url)
            rows.extend(board.anuncios)
            for row in board.anuncios:
                row["fuente_original"] = row.get("fuente", "gestiona")
            truncated |= board.truncated
            clicks += board.clicks
        except Exception:
            truncated = True

        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})

        def fetch_page(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != "www.bandomovil.com":
                raise ValueError("unexpected archive redirect")
            return response.text

        mirror_rows, pages, mirror_truncated = read_bandomovil_archive(fetch_page)
        for row in mirror_rows:
            row["fuente_original"] = "bandomovil"
        rows.extend(mirror_rows)
        clicks += max(0, pages - 1)
        truncated |= mirror_truncated
        return BoardResult(board_url=board_url, anuncios=_dedupe_rows(rows), clicks=clicks, truncated=truncated)

    @staticmethod
    def _empty(path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
