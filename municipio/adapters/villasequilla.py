"""Capture Villasequilla's Gestiona board and municipal Bandomóvil archive."""
from __future__ import annotations

import hashlib
import re
import time
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://ayuntamientodevillasequilla.sedelectronica.es/board/"
BANDOMOVIL_URL = "https://www.bandomovil.com/villasequilla"
USER_AGENT = "homes-municipio-villasequilla/1.0"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_LISTING = re.compile(r"^/villasequilla/(\d+)/0/?$")
_PAGINATION = re.compile(r"/web\.php\?municipio=villasequilla&(?:amp;)?pag=(\d+)")


def _published_date(value: str) -> str | None:
    """Convert an explicitly printed Bandomóvil date to ISO, without guessing."""
    match = re.search(r"(\d{1,2})[-/]([A-Za-zÁÉÍÓÚáéíóú]+)[-/](\d{4})", value)
    if not match:
        return None
    month = MONTHS.get(unicodedata.normalize("NFD", match.group(2).lower()).encode("ascii", "ignore").decode())
    if not month:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_bandomovil_page(page: str, page_url: str = BANDOMOVIL_URL) -> tuple[list[dict[str, Any]], list[int]]:
    """Parse one publicly exposed archive page and its available page numbers."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for anchor in soup.select("ul.post-list a[href]"):
        href = anchor.get("href", "")
        href_host = urlparse(href).hostname
        if href_host not in (None, "www.bandomovil.com", "bandomovil.com"):
            continue
        match = _LISTING.fullmatch(urlparse(href).path)
        if not match:
            continue
        article_id = match.group(1)
        card = anchor.select_one(".post-details")
        if card is None:
            continue
        title_el = card.select_one("h3")
        date_el = card.select_one(".post-publication")
        category_el = card.select_one(".badge")
        body_el = card.select_one(".comunicadobody")
        title = title_el.get_text(" ", strip=True) if title_el else ""
        if not title:
            continue
        detail_url = urljoin(BANDOMOVIL_URL, href)
        rows.append({
            "id": f"villasequilla-bandomovil-{article_id}",
            "fuente": "bandomovil_villasequilla",
            "fuente_origen": "bandomovil_villasequilla",
            "url": detail_url,
            "titulo": title,
            "fecha_publicacion": _published_date(date_el.get_text(" ", strip=True) if date_el else ""),
            "categoria": category_el.get_text(" ", strip=True) if category_el else None,
            "descripcion": body_el.get_text(" ", strip=True) if body_el else None,
            "archivo": None,
            "procedimiento": None,
            "adjuntos": [],
        })
    pages = {int(m.group(1)) for m in _PAGINATION.finditer(page)}
    return rows, sorted(pages)


def _detail_fields(page: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    card = soup.select_one(".post-details")
    if not card:
        raise ValueError("Bandomóvil detail page has no post details")
    body = card.select_one(".comunicadobody")
    title = card.select_one("h3")
    published = card.select_one(".post-publication")
    category = card.select_one(".badge")
    attachments = []
    for link in card.select("a[href]"):
        target = urljoin(BANDOMOVIL_URL, link.get("href", ""))
        if urlparse(target).scheme in ("http", "https"):
            attachments.append({"url": target, "titulo": link.get_text(" ", strip=True) or None})
    return {
        "titulo": title.get_text(" ", strip=True) if title else None,
        "fecha_publicacion": _published_date(published.get_text(" ", strip=True) if published else ""),
        "categoria": category.get_text(" ", strip=True) if category else None,
        "descripcion": body.get_text(" ", strip=True) if body else None,
        "adjuntos": attachments,
    }


def read_bandomovil(
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = 100,
    delay_s: float = 0.0,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read every page advertised by the archive, then enrich every detail page."""
    if fetch is None:
        def fetch(url: str) -> str:
            request = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(request, timeout=30) as response:
                payload = response.read(2_000_001)
                if len(payload) > 2_000_000:
                    raise ValueError(f"Bandomóvil page exceeds 2 MB: {url}")
                return payload.decode(response.headers.get_content_charset() or "utf-8", errors="replace")

    first = fetch(BANDOMOVIL_URL)
    rows, page_numbers = parse_bandomovil_page(first)
    pages_visited = 1
    truncated = False
    for page_no in page_numbers:
        # The list route is the same page as paginator values 0 and 1.
        if page_no in (0, 1):
            continue
        if pages_visited >= max_pages:
            truncated = True
            break
        url = "https://www.bandomovil.com/web.php?" + urlencode({"municipio": "villasequilla", "pag": page_no})
        try:
            if delay_s:
                time.sleep(delay_s)
            html = fetch(url)
        except Exception:
            truncated = True
            continue
        page_rows, _ = parse_bandomovil_page(html, url)
        if not page_rows:
            truncated = True
        rows.extend(page_rows)
        pages_visited += 1

    if len(page_numbers) > max_pages:
        truncated = True
    # Archive cards can abbreviate the message. Public detail pages contain the
    # complete text and attachment links, so preserve them where accessible.
    seen: set[str] = set()
    complete_rows: list[dict[str, Any]] = []
    for row in rows:
        if row["id"] in seen:
            continue
        seen.add(row["id"])
        try:
            if delay_s:
                time.sleep(delay_s)
            detail = _detail_fields(fetch(row["url"]))
            row.update({key: value for key, value in detail.items() if value is not None})
            pages_visited += 1
        except Exception:
            truncated = True
        complete_rows.append(row)
    return complete_rows, pages_visited, truncated


def _dedupe(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate cross-posted announcements by explicit title and date."""
    result: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        title = unicodedata.normalize("NFKC", str(row.get("titulo") or "")).casefold()
        title = re.sub(r"\s+", " ", title).strip()
        day = str(row.get("fecha_publicacion") or "")
        if not title:
            result[(str(row.get("id")), "")] = row
            continue
        key = (title, day)
        if key not in result:
            result[key] = row
        else:
            existing = result[key]
            urls = list(existing.get("fuentes_urls") or [existing.get("url")])
            if row.get("url") not in urls:
                urls.append(row.get("url"))
            existing["fuentes_urls"] = [url for url in urls if url]
            for field in ("descripcion", "adjuntos", "categoria", "procedimiento", "expediente"):
                if not existing.get(field) and row.get(field):
                    existing[field] = row[field]
    return list(result.values())


class VillasequillaAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal adapter; projects are disabled because no reliable feed exists."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.villasequilla.com")

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        bando_rows, pages_visited, bando_truncated = read_bandomovil()
        return BoardResult(
            board_url=board_url,
            anuncios=_dedupe([*board.anuncios, *bando_rows]),
            clicks=board.clicks + pages_visited,
            truncated=board.truncated or bando_truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable official planning feed was identified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
