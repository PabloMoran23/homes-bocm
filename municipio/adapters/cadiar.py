"""Capture all public notices from Cádiar's official public notice sources."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://cadiar.es/ayuntamiento/tablon-de-anuncios-y-edictos/"
ARCHIVE_HOST = "cadiar.es"
DEFAULT_MAX_ARCHIVE_PAGES = 30
DATE_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso_date(value: str | None) -> str | None:
    match = DATE_DMY.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _official_url(url: str, base_url: str) -> bool:
    parsed = urlparse(urljoin(base_url, url))
    return parsed.scheme == "https" and parsed.hostname == ARCHIVE_HOST


def parse_archive_page(page_html: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one page of the old municipal archive and its explicit next link."""
    soup = BeautifulSoup(page_html, "html.parser")
    heading = soup.find("h1", string=re.compile(r"tabl[oó]n de anuncios y edictos", re.I))
    cards = soup.select(".ficha_pdf")
    if heading is None or not cards:
        raise ValueError(f"Cádiar archive page is not the expected notice list: {page_url}")

    rows: list[dict[str, Any]] = []
    for card in cards:
        title_heading = card.find("h4")
        title_link = title_heading.find("a", href=True) if title_heading else None
        title = title_heading.get_text(" ", strip=True) if title_heading else ""
        if not title or title_link is None:
            # The live archive contains a blank template card; it is not a notice.
            continue
        attachment_url = urljoin(page_url, title_link["href"])
        if not _official_url(attachment_url, page_url):
            continue
        date_el = card.select_one(".fecha_doc")
        description_el = card.select_one(".descripcion_doc")
        description = description_el.get_text(" ", strip=True) if description_el else None
        identity = attachment_url.split("#", 1)[0]
        attachments = [{"titulo": title_link.get("title") or title, "url": attachment_url}]
        rows.append(
            {
                "id": "cadiar-archive-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24],
                "fuente": "cadiar_web_municipal",
                "sede": ARCHIVE_HOST,
                "url": page_url,
                "url_documento": attachment_url,
                "titulo": title,
                "fecha_publicacion": _iso_date(date_el.get_text(" ", strip=True) if date_el else None),
                "descripcion": description,
                "adjuntos": attachments,
            }
        )

    next_link = soup.select_one('a[rel~="next"][href], .pagination a.next[href], a.next.page-numbers[href]')
    if next_link is None:
        next_link = next(
            (a for a in soup.select("a[href]") if a.get_text(" ", strip=True).lower() in {"siguiente", "next", "›", "→"}),
            None,
        )
    next_url = urljoin(page_url, next_link["href"]) if next_link else None
    if next_url and not _official_url(next_url, page_url):
        next_url = None
    return rows, next_url


def crawl_archive(
    start_url: str,
    *,
    fetch: Callable[[str], str],
    max_pages: int = DEFAULT_MAX_ARCHIVE_PAGES,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Follow every explicit pagination link, deduplicating by stable document ID."""
    rows: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    next_url: str | None = start_url
    pages = 0
    truncated = False
    while next_url:
        if next_url in seen:
            truncated = True
            break
        if pages >= max_pages:
            truncated = True
            break
        seen.add(next_url)
        try:
            page_html = fetch(next_url)
            page_rows, following = parse_archive_page(page_html, next_url)
        except Exception:
            if pages == 0:
                raise
            truncated = True
            break
        pages += 1
        for row in page_rows:
            rows.setdefault(row["id"], row)
        if following and following in seen:
            truncated = True
            break
        next_url = following
    return list(rows.values()), pages, truncated


class CadiarAyuntamientoAdapter(AyuntamientoAdapter):
    """Gestiona shared reader unioned with the historic municipal notice page."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://cadiar.sedelectronica.es/")

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))

        def fetch(url: str) -> str:
            request = Request(url, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-cadiar/1.0")})
            with urlopen(request, timeout=30) as response:
                content = response.read(2_000_001)
                if len(content) > 2_000_000:
                    raise ValueError(f"Cádiar archive page exceeds response bound: {url}")
                return content.decode(response.headers.get_content_charset() or "utf-8")

        try:
            archive_rows, archive_pages, archive_truncated = crawl_archive(ARCHIVE_URL, fetch=fetch)
        except Exception:
            # Keep the working Gestiona capture while marking the missing
            # municipal archive as a coverage gap.
            archive_rows, archive_pages, archive_truncated = [], 0, True
        union: dict[str, dict[str, Any]] = {}
        for row in board.anuncios:
            row.setdefault("fuente_origen", "gestiona")
            union.setdefault(row["id"], row)
        for row in archive_rows:
            row.setdefault("fuente_origen", "archivo_web_municipal")
            union.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=board.clicks + max(archive_pages - 1, 0),
            truncated=board.truncated or archive_truncated,
        )

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
