"""Reader for the official municipal notice board published by Poblete."""
from __future__ import annotations

import re
from datetime import date
from html import unescape
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE_URL = "https://poblete.es"
BOARD_URL = f"{BASE_URL}/tablon-anuncios"
USER_AGENT = "homes-municipio-poblete/1.0"
_NOTICE = re.compile(r"/tablon/(\d+)/")
_PAGE = re.compile(r"fncPaginacion\((\d+)\)")
_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
MAX_LISTING_PAGES = 100


def _iso(value: str | None) -> str | None:
    match = _DMY.search(value or "")
    if not match:
        return None
    try:
        return date(*(int(part) for part in (match[3], match[2], match[1]))).isoformat()
    except ValueError:
        return None


def parse_listing(html: str, page_url: str) -> tuple[list[dict], int | None, bool]:
    """Return page notices, next page number, and whether the pager is terminal."""
    soup = BeautifulSoup(html, "html.parser")
    rows = {}
    for article in soup.select("article.ordenanza"):
        link = article.select_one("h1 a[href]")
        if not link:
            continue
        url = urljoin(page_url, unescape(link["href"]).strip())
        if urlparse(url).hostname not in {"poblete.es", "www.poblete.es"}:
            continue
        match = _NOTICE.search(urlparse(url).path)
        title = link.get_text(" ", strip=True)
        if not match or not title:
            continue
        notice_id = match.group(1)
        rows[notice_id] = {
            "id": f"poblete-tablon-{notice_id}",
            "fuente": "tablon_municipal",
            "documento_id": notice_id,
            "url": url,
            "titulo": title,
            "fecha_publicacion": _iso((article.select_one(".fecha") or {}).get_text(" ", strip=True)
                                       if article.select_one(".fecha") else None),
        }
    next_page = None
    for control in soup.select(".controlesPaginacion .botonSiguiente[onclick]"):
        match = _PAGE.search(control.get("onclick", ""))
        if match:
            next_page = int(match.group(1))
            break
    terminal = bool(soup.select_one(".controlesPaginacion .botonSiguienteOff"))
    if next_page is None and not terminal:
        raise ValueError(f"La respuesta no parece un listado del tablón: {page_url}")
    return list(rows.values()), next_page, terminal


def parse_notice(html: str, url: str, listing_row: dict) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    ficha = soup.select_one(".fichaOferta")
    if not ficha:
        raise ValueError(f"La respuesta no parece un detalle del tablón: {url}")
    title = ficha.find("h1")
    row = dict(listing_row)
    if title and title.get_text(" ", strip=True):
        row["titulo"] = title.get_text(" ", strip=True)
    date_text = ficha.select_one("p.fecha")
    if date_text:
        row["fecha_publicacion"] = _iso(date_text.get_text(" ", strip=True)) or row.get("fecha_publicacion")
    attachments = {}
    for anchor in ficha.select("a[href]"):
        target = urljoin(url, unescape(anchor["href"]).strip())
        path = urlparse(target).path
        if urlparse(target).hostname in {"poblete.es", "www.poblete.es"} and "/ARCHIVO/documentos/" in path:
            attachments.setdefault(target, {
                "titulo": anchor.get_text(" ", strip=True) or "Documento adjunto",
                "url": target,
            })
    if attachments:
        row["adjuntos"] = list(attachments.values())
    # Keep any descriptive source text when present, excluding headings, date
    # metadata, and attachment link labels.
    description_node = BeautifulSoup(str(ficha), "html.parser")
    for node in description_node.select(".bloqueAdjuntos, .adjuntosNoticia, .documentoAdjunto"):
        node.decompose()
    description = description_node.get_text(" ", strip=True)
    if title:
        description = description.replace(title.get_text(" ", strip=True), "", 1)
    if date_text:
        description = description.replace(date_text.get_text(" ", strip=True), "", 1)
    for label in ("DOCUMENTOS ADJUNTOS", "Documento"):
        description = description.replace(label, "")
    description = " ".join(description.split())
    if description:
        row["descripcion"] = description
    return row


class PobleteAyuntamientoAdapter(AyuntamientoAdapter):
    BOARD_URL = BOARD_URL

    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or BASE_URL)

    @staticmethod
    def _fetch(url: str) -> str:
        request = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=30) as response:
            final_host = urlparse(response.geturl()).hostname
            if final_host not in {"poblete.es", "www.poblete.es"}:
                raise ValueError(f"Redirección fuera del dominio municipal: {response.geturl()}")
            payload = response.read(2_000_001)
            if len(payload) > 2_000_000:
                raise ValueError(f"Página municipal demasiado grande: {url}")
            return payload.decode(response.headers.get_content_charset() or "utf-8", "replace")

    def read_anuncios(self, board_url: str) -> BoardResult:
        records: dict[str, dict] = {}
        truncated = False
        page_url = board_url
        page_number = 1
        seen_pages: set[str] = set()
        while page_url and len(seen_pages) < MAX_LISTING_PAGES:
            canonical = page_url.rstrip("/")
            if canonical in seen_pages:
                truncated = True
                break
            seen_pages.add(canonical)
            try:
                listing_html = self._fetch(page_url)
                page_rows, next_page, terminal = parse_listing(listing_html, page_url)
            except Exception:
                if not records:
                    raise
                truncated = True
                break
            for listing_row in page_rows:
                key = listing_row["id"]
                if key in records:
                    continue
                try:
                    detail_html = self._fetch(listing_row["url"])
                    records[key] = parse_notice(detail_html, listing_row["url"], listing_row)
                except Exception:
                    truncated = True
                    # Preserve the board entry even when its detail endpoint fails.
                    records[key] = listing_row
            if terminal or next_page is None:
                page_url = None
                break
            if next_page <= page_number:
                truncated = True
                break
            page_number = next_page
            page_url = f"{BOARD_URL}/{page_number}"
        if page_url:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, len(seen_pages) - 1), truncated=truncated)

    # The current authority site does not provide a verified machine-readable
    # planning feed. These methods are required by the shared adapter interface;
    # both planning and licence capture are disabled in the municipal manifest.
    @staticmethod
    def _write_empty(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)
