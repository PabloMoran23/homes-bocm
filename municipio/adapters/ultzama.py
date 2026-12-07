"""Complete public notice capture from Ultzama's municipal transparency archive."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SOURCE = "https://ultzama.eus/es/transparencia"
HOST = "ultzama.eus"
DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
MAX_PAGES = 100


def _iso(value: str) -> str | None:
    match = DATE.match(value.strip())
    if not match:
        return None
    d, m, y = map(int, match.groups())
    try:
        return datetime(y, m, d).date().isoformat()
    except ValueError:
        return None


def parse_page(page: str, page_url: str) -> tuple[list[dict], dict[str, int]]:
    """Parse all notice entries, plus the observed last page for both archives."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    for row in soup.select(".documents-block tbody tr"):
        anchor = row.select_one("a[href]")
        if not anchor:
            continue
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or parsed.hostname != HOST:
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        labels = [x.get_text(" ", strip=True) for x in row.select("span.label") if x.get_text(strip=True)]
        small = row.select_one("small")
        date = _iso(small.get_text(" ", strip=True)) if small else None
        key = "ultzama-anuncio-" + hashlib.sha256(url.split("#", 1)[0].encode()).hexdigest()[:24]
        category = next((x for x in labels if x.lower() != "tablón de anuncios"), None)
        records.setdefault(key, {
            "id": key, "fuente": "ayuntamiento_ultzama", "url": url, "titulo": title,
            "fecha_publicacion": date, "categoria": category,
            "etiquetas": labels,
        })
    pages = {}
    for kind in ("posts-page", "documents-page"):
        values = []
        for link in soup.select(f'.pagination a[href*="{kind}="]'):
            try:
                values.append(int(parse_qs(urlparse(link["href"]).query).get(kind, ["1"])[0]))
            except ValueError:
                pass
        current = 1
        for link in soup.select(f'.pagination li.active'):
            try:
                current = int(link.get_text(strip=True))
                break
            except ValueError:
                pass
        pages[kind] = max(values + [current])
    return list(records.values()), pages


def _page_url(board_url: str, kind: str, number: int) -> str:
    parsed = urlparse(board_url)
    query = parse_qs(parsed.query)
    query[kind] = [str(number)]
    return urlunparse(parsed._replace(query=urlencode(query, doseq=True)))


def read_ultzama(board_url: str, *, fetch=None, max_pages: int = MAX_PAGES) -> BoardResult:
    session = requests.Session()
    session.headers.update({"User-Agent": "homes-municipio-ultzama/1.0"})
    if fetch is None:
        def fetch(url):
            response = session.get(url, timeout=30)
            response.raise_for_status()
            return response.text
    results: dict[str, dict] = {}
    visited = 0
    truncated = False
    # Each archive has its own independent pagination. The two sets are unioned.
    initial = fetch(board_url)
    rows, totals = parse_page(initial, board_url)
    results.update((r["id"], r) for r in rows)
    visited += 1
    for kind, last in totals.items():
        if last > max_pages:
            last = max_pages
            truncated = True
        for number in range(2, last + 1):
            url = _page_url(board_url, kind, number)
            try:
                body = fetch(url)
                rows, _ = parse_page(body, url)
                if not rows:
                    truncated = True
                    break
                results.update((r["id"], r) for r in rows)
                visited += 1
            except Exception:
                truncated = True
                break
    return BoardResult(board_url=board_url, anuncios=list(results.values()), clicks=visited - 1, truncated=truncated)


def read_all_sources(board_url: str) -> BoardResult:
    """Union the current Gestiona board and the municipality's paginated archive."""
    by_id = {}
    clicks = 0
    truncated = False
    try:
        active = read_board(board_url)
        by_id.update((row["id"], row) for row in active.anuncios)
        clicks += active.clicks
        truncated |= active.truncated
    except Exception:
        truncated = True
    try:
        archive = read_ultzama(SOURCE)
        by_id.update((row["id"], row) for row in archive.anuncios)
        clicks += archive.clicks
        truncated |= archive.truncated
    except Exception:
        truncated = True
    if not by_id:
        raise RuntimeError("No se pudo leer el tablón Gestiona ni el archivo municipal")
    return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)


class UltzamaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_all_sources(board_url)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified planning inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
