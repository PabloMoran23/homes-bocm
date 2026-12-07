"""Read the full public electronic notice board of Cariño."""
from __future__ import annotations

import hashlib
import re
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.concellodecarino.gal/sxc/es/informacion/tablon/"
BOARD_HOST = "sede.concellodecarino.gal"
PAGE_SIZE = 10
USER_AGENT = "homes-municipio-carino/1.0"
_DMY = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*$")
_EXPEDIENTE = re.compile(r"\bEXP(?:EDIENTE)?\s*:\s*([^\s]+)", re.I)
_PROCEDURE = re.compile(r"\bPROCEDIMIENTO\s*:\s*(.+?)(?:\s+EXP(?:EDIENTE)?\s*:|$)", re.I)


def _iso_dmy(value: str | None) -> str | None:
    match = _DMY.match(value or "")
    if not match:
        return None
    try:
        return date(*(int(part) for part in reversed(match.groups()))).isoformat()
    except ValueError:
        return None


def _fetch(request: urllib.request.Request) -> str:
    with urllib.request.urlopen(request, timeout=40) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status}: {request.full_url}")
        return response.read().decode(response.headers.get_content_charset() or "utf-8", "replace")


def _listing_rows(page: str, base_url: str) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for block in soup.select(".noticia"):
        link = block.select_one('h3 a[href]')
        if not link:
            continue
        source_url = urljoin(base_url, link.get("href", ""))
        if urlparse(source_url).hostname != BOARD_HOST or "/informacion/tablon/" not in urlparse(source_url).path:
            continue
        paragraphs = block.find_all("p", recursive=False)
        published = next((_iso_dmy(p.get_text(" ", strip=True)) for p in paragraphs
                          if _iso_dmy(p.get_text(" ", strip=True))), None)
        title = next((p.get_text(" ", strip=True) for p in paragraphs
                      if p.get_text(" ", strip=True) and not _iso_dmy(p.get_text(" ", strip=True))), "")
        if not title:
            title = link.get_text(" ", strip=True)
        rows.append({
            "id": "carino-sxc-" + hashlib.sha256(source_url.encode("utf-8")).hexdigest()[:24],
            "fuente": "sxc_carino",
            "url": source_url,
            "titulo": title,
            "categoria": link.get_text(" ", strip=True) or None,
            "fecha_publicacion": published,
        })
    return rows


def _next_pages(page: str, current_url: str) -> list[str]:
    soup = BeautifulSoup(page, "html.parser")
    links = []
    for anchor in soup.select('#pagination a[href], .pagination a[href], a[rel="next"]'):
        url = urljoin(current_url, anchor.get("href", ""))
        parsed = urlparse(url)
        if parsed.hostname == BOARD_HOST and url not in links:
            links.append(url)
    return links


def _read_listing_range(board_url: str, start: date, end: date,
                        fetch: Callable[[urllib.request.Request], str],
                        max_pages: int = 100) -> tuple[list[dict], int, bool]:
    """Submit the official date filter, then follow any exposed pagination."""
    body = urllib.parse.urlencode({
        "search": "search",
        "startDate": start.strftime("%d/%m/%Y"),
        "endDate": end.strftime("%d/%m/%Y"),
    }).encode("ascii")
    request = urllib.request.Request(board_url, data=body, headers={
        "User-Agent": USER_AGENT,
        "Content-Type": "application/x-www-form-urlencoded",
    })
    content = fetch(request)
    if "formBuscadorNoticias" not in content:
        raise ValueError(f"La respuesta no parece el tablón de Cariño: {board_url}")
    rows_by_url: dict[str, dict] = {}
    pages = 0
    truncated = False
    queue = [(content, board_url)]
    seen_urls = {board_url}
    while queue:
        html, page_url = queue.pop(0)
        pages += 1
        for row in _listing_rows(html, board_url):
            rows_by_url.setdefault(row["url"], row)
        for next_url in _next_pages(html, page_url):
            if next_url in seen_urls:
                truncated = True
                continue
            seen_urls.add(next_url)
            if pages + len(queue) >= max_pages:
                truncated = True
                continue
            queue.append((fetch(urllib.request.Request(next_url, headers={"User-Agent": USER_AGENT})), next_url))
    return list(rows_by_url.values()), pages, truncated


def _read_detail(row: dict, fetch: Callable[[urllib.request.Request], str]) -> dict:
    html = fetch(urllib.request.Request(row["url"], headers={"User-Agent": USER_AGENT}))
    soup = BeautifulSoup(html, "html.parser")
    container = soup.select_one(".fondoContendor .col-md-9") or soup.select_one(".fondoContendor")
    article = container.select_one(".article") if container else None
    if article is None:
        raise ValueError(f"No se encontró el contenido del anuncio: {row['url']}")
    body = BeautifulSoup(str(article), "html.parser")
    for attachments_block in body.select(".listado-pag"):
        attachments_block.decompose()
    text = re.sub(r"\s+", " ", body.get_text(" ", strip=True)).strip()
    all_text = re.sub(r"\s+", " ", container.get_text(" ", strip=True)).strip()
    expediente = _EXPEDIENTE.search(all_text)
    procedure = _PROCEDURE.search(all_text)
    title = container.select_one("p.top40")
    attachments = []
    for anchor in container.select('a[href*="/recursos/downloads/"]'):
        url = urljoin(row["url"], anchor["href"])
        if urlparse(url).scheme in {"http", "https"} and urlparse(url).hostname == BOARD_HOST:
            attachments.append({"titulo": anchor.get_text(" ", strip=True), "url": url})
    attachments = list({item["url"]: item for item in attachments}.values())
    category_heading = container.select_one("h2")
    category = category_heading.get_text(" ", strip=True) if category_heading else row.get("categoria")
    row.update({
        "titulo": title.get_text(" ", strip=True) if title else row["titulo"],
        "categoria": category,
        "expediente": expediente.group(1).rstrip(".,;") if expediente else None,
        "descripcion": text or None,
        "procedimiento": procedure.group(1).strip() if procedure else None,
        "adjuntos": attachments,
    })
    return row


class CarinoAyuntamientoAdapter(AyuntamientoAdapter):
    """Cariño SXC announcements; date search exposes archived records."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return self.capture(board_url)

    @classmethod
    def capture(cls, board_url: str, *, fetch: Callable[[urllib.request.Request], str] | None = None,
                today: date | None = None) -> BoardResult:
        fetch = fetch or _fetch
        today = today or date.today()
        # Large date ranges are split whenever the server returns a full page.
        # This avoids silently losing rows when the search endpoint caps results.
        pending = [(date(1900, 1, 1), today)]
        listings: dict[str, dict] = {}
        pages = 0
        truncated = False
        while pending:
            start, end = pending.pop()
            try:
                rows, count, page_gap = _read_listing_range(board_url, start, end, fetch)
            except Exception:
                if start < end:
                    middle = start + (end - start) // 2
                    pending.extend([(middle + timedelta(days=1), end), (start, middle)])
                else:
                    truncated = True
                continue
            pages += count
            truncated = truncated or page_gap
            for row in rows:
                listings.setdefault(row["url"], row)
            if len(rows) >= PAGE_SIZE:
                if start == end:
                    truncated = True
                    continue
                middle = start + (end - start) // 2
                pending.extend([(middle + timedelta(days=1), end), (start, middle)])

        records = []
        for row in sorted(listings.values(), key=lambda item: (item.get("fecha_publicacion") or "", item["url"])):
            try:
                records.append(_read_detail(row, fetch))
                pages += 1
            except Exception:
                truncated = True
                # Keep the official listing evidence even if its detail page failed.
                records.append(row)
        return BoardResult(board_url=board_url, anuncios=records, clicks=max(0, pages - 1), truncated=truncated)

    @staticmethod
    def _write_empty(path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)
