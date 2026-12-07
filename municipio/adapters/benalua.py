"""Benalúa adapter. Public planning/licence registers were not verified."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


ARCHIVE_URL = "https://www.benalua.es/participacion/anuncios/"
ARCHIVE_HOST = "www.benalua.es"
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DATE = re.compile(r"\b(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s+(?:de\s+)?(\d{4})\b", re.I)


def _date(text: str) -> str | None:
    match = _DATE.search(text.lower())
    if not match:
        return None
    day, month, year = match.groups()
    number = _MONTHS.get(month)
    if not number or not 1 <= int(day) <= 31:
        return None
    return f"{int(year):04d}-{number:02d}-{int(day):02d}"


def _same_site(url: str) -> bool:
    return urlparse(url).hostname == ARCHIVE_HOST


def _archive_cards(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str], bool]:
    soup = BeautifulSoup(page, "html.parser")
    listing = soup.select_one(".resultados_listado")
    if listing is None:
        raise ValueError(f"Municipal announcements archive has no listing container: {page_url}")
    cards: dict[str, dict[str, Any]] = {}
    for item in listing.select("li.elementoListado"):
        links = item.select("a[href]")
        detail = next((urljoin(page_url, a["href"]) for a in links if _same_site(urljoin(page_url, a["href"])) and "/participacion/anuncios/" in urlparse(urljoin(page_url, a["href"])).path.rstrip("/")), None)
        if not detail:
            continue
        title = next((a.get_text(" ", strip=True) for a in links if a.get_text(" ", strip=True).lower() != "ir al detalle"), "")
        if not title:
            title = item.get_text(" ", strip=True)
        if not title:
            continue
        canonical = detail.split("?", 1)[0].rstrip("/") + "/"
        cards.setdefault(canonical, {"title": title, "url": canonical, "listing_text": item.get_text(" ", strip=True)})

    pages: list[str] = []
    navs = soup.select(".paginacion a[href], .pagination a[href], nav a[rel='next'], a[rel='next']")
    for anchor in navs:
        target = urljoin(page_url, anchor["href"])
        if _same_site(target) and target not in pages:
            pages.append(target)
    has_listing = bool(listing.select("li.elementoListado")) or "no hay resultados" in listing.get_text(" ", strip=True).lower()
    return list(cards.values()), pages, has_listing


def _parse_archive_notice(html: str, item: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".contenido")
    if content is None:
        raise ValueError(f"Municipal announcement detail has no content: {item['url']}")
    title_node = soup.select_one("h1.tituloCabecera") or content.select_one("h1, h2, h3")
    title = title_node.get_text(" ", strip=True) if title_node else item["title"]
    article = soup.select_one(".formatter.ContenidoSAGA") or content
    plain = article.get_text(" ", strip=True)
    dates = [_date(t) for t in (plain, item["listing_text"])]
    date = next((value for value in dates if value), None)
    attachments: dict[str, dict[str, str]] = {}
    for anchor in content.select("a[href]"):
        url = urljoin(item["url"], anchor["href"])
        text = anchor.get_text(" ", strip=True)
        if ".pdf" in url.lower() or "pdf" in text.lower():
            attachments.setdefault(url, {"titulo": text or "Documento adjunto", "url": url})
    digest = hashlib.sha256(item["url"].encode()).hexdigest()[:20]
    return {
        "id": f"benalua-web-anuncio-{digest}",
        "fuente": "web_municipal_anuncios",
        "fuente_url": ARCHIVE_URL,
        "url": item["url"],
        "titulo": title,
        "fecha_publicacion": date,
        "categoria": "Anuncios",
        "descripcion": plain,
        "adjuntos": list(attachments.values()),
    }


def _read_archive(fetch) -> tuple[list[dict[str, Any]], int, bool]:
    queue = [ARCHIVE_URL]
    visited: set[str] = set()
    cards: dict[str, dict[str, Any]] = {}
    seen_signatures: set[tuple[str, ...]] = set()
    truncated = False
    while queue and len(visited) < 100:
        page_url = queue.pop(0)
        if page_url in visited:
            continue
        visited.add(page_url)
        try:
            body = fetch(page_url)
            page_cards, next_pages, valid = _archive_cards(body, page_url)
            if not valid:
                truncated = True
            signature = tuple(sorted(item["url"] for item in page_cards))
            if signature and signature in seen_signatures and next_pages:
                truncated = True
            seen_signatures.add(signature)
            for item in page_cards:
                cards.setdefault(item["url"], item)
            queue.extend(url for url in next_pages if url not in visited and url not in queue)
        except Exception:
            truncated = True
    if queue:
        truncated = True

    rows = []
    for item in cards.values():
        try:
            rows.append(_parse_archive_notice(fetch(item["url"]), item))
        except Exception:
            truncated = True
    return rows, len(visited), truncated


class BenaluaAyuntamientoAdapter(AyuntamientoAdapter):
    """No project or granted-licence feed is exposed by the verified sources."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://benalua.sedelectronica.es")

    def read_anuncios(self, board_url: str, *, fetch_html=None, board_reader=read_board) -> BoardResult:
        """Union the complete Gestiona board with the municipal announcements archive.

        Gestiona still uses the shared session/pagination reader. The council's
        separate Anuncios archive is an additional official publication list.
        ``fetch_html`` and ``board_reader`` are injection points for deterministic
        regression tests; production uses public read-only HTTP.
        """
        board = board_reader(board_url)

        def fetch(url: str) -> str:
            if fetch_html is not None:
                return fetch_html(url)
            request = Request(url, headers={"User-Agent": "homes-municipio-benalua/1.0"})
            with urlopen(request, timeout=30) as response:
                body = response.read(2_000_001)
                if len(body) > 2_000_000:
                    raise ValueError("Municipal announcement page exceeds 2 MB")
                return body.decode(response.headers.get_content_charset() or "utf-8", "replace")

        archive, pages, archive_truncated = _read_archive(fetch)
        by_id = {row["id"]: row for row in board.anuncios}
        for row in archive:
            by_id.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=board.clicks + max(0, pages - 1),
            truncated=board.truncated or archive_truncated,
        )

    @staticmethod
    def _empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public register of granted licences")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
