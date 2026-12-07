"""Municipal notices from the live Gestiona board and official web archive."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/Tablon-de-Anucios-y-Edictos/"
OFFICIAL_FEEDS = (
    ARCHIVE_URL,
    "https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/Bandos/",
    "https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/Convocatorias/",
    "https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/actas/",
    "https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/juntas/",
    "https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/Ordenanzas/",
    "https://www.elcerrodeandevalo.es/es/ayuntamiento/publicaciones-oficiales/Comisiones/",
)
SEDE_BOARD_URL = "https://elcerrodeandevalo.sedelectronica.es/board/"
ARCHIVE_ROOT = "/export/sites/elcerro/es/ayuntamiento/publicaciones-oficiales/.galleries/publicaciones-oficiales/"
MAX_ARCHIVE_PAGES = 100
USER_AGENT = "homes-municipio-anuncios/1.0"


def parse_archive_page(page_html: str, page_url: str) -> tuple[list[dict], list[str]]:
    """Return every municipal board/edict attachment and official pagination URL."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        href = anchor.get("href", "")
        path = urlparse(urljoin(page_url, href)).path
        if not path.startswith("/export/sites/elcerro/") or not path.lower().endswith((".pdf", ".doc", ".docx", ".odt", ".rtf", ".xls", ".xlsx", ".zip")):
            continue
        target = urljoin(page_url, href).split("#", 1)[0]
        if urlparse(target).hostname != "www.elcerrodeandevalo.es":
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            title = Path(path).stem.replace("-", " ")
        if path.startswith(ARCHIVE_ROOT):
            remainder = path[len(ARCHIVE_ROOT):]
            section = remainder.split("/", 1)[0]
            if "/" not in remainder:
                section = urlparse(page_url).path.rstrip("/").split("/")[-1]
        else:
            section = urlparse(page_url).path.rstrip("/").split("/")[-1]
        stable = "el-cerro-archive-" + hashlib.sha256(target.encode()).hexdigest()[:24]
        rows.setdefault(stable, {
            "id": stable,
            "fuente": "web_municipal_archive",
            "sede": "www.elcerrodeandevalo.es",
            "documento_id": Path(path).name,
            "url": target,
            "titulo": title,
            "categoria": section,
            "archivo_url": page_url,
        })

    pages = []
    listing_path = urlparse(page_url).path
    for anchor in soup.select('a[href*="pagegalleryfiles--="]'):
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.hostname == urlparse(ARCHIVE_URL).hostname and parsed.path == listing_path:
            pages.append(target.split("#", 1)[0])
    return list(rows.values()), list(dict.fromkeys(pages))


class ElCerroDeAndevaloAdapter(AyuntamientoAdapter):
    """Complete current-board capture plus the municipality's published archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        live = read_board(SEDE_BOARD_URL, delay_s=0.25, insecure_ssl=True)
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        archive_rows: dict[str, dict] = {}
        seen_pages: set[str] = set()
        truncated = live.truncated
        for feed_url in OFFICIAL_FEEDS:
            try:
                response = session.get(feed_url, timeout=30, verify=False)
            except requests.RequestException:
                truncated = True
                continue
            if response.status_code != 200 or urlparse(response.url).hostname != urlparse(ARCHIVE_URL).hostname:
                truncated = True
                continue
            first_rows, pagination = parse_archive_page(response.text, response.url)
            for record in first_rows:
                archive_rows.setdefault(record["id"], record)
            # Freeze each feed's page count from its first response. Some CMS
            # pages retain pager links that would otherwise make a crawl loop.
            indices = {
                int(parse_qs(urlparse(page).query).get("pagegalleryfiles--", ["1"])[0])
                for page in pagination
            }
            max_page = max(indices or {1})
            if max_page > MAX_ARCHIVE_PAGES:
                truncated = True
                max_page = MAX_ARCHIVE_PAGES
            seen_pages.add(feed_url)
            for page_number in range(2, max_page + 1):
                normalized = f"{feed_url}?pagegalleryfiles--={page_number}"
                seen_pages.add(normalized)
                try:
                    response = session.get(normalized, timeout=30, verify=False)
                except requests.RequestException:
                    truncated = True
                    continue
                if response.status_code != 200 or urlparse(response.url).hostname != urlparse(ARCHIVE_URL).hostname:
                    truncated = True
                    continue
                records, _ = parse_archive_page(response.text, response.url)
                for record in records:
                    archive_rows.setdefault(record["id"], record)
        merged: dict[str, dict] = {row["id"]: row for row in live.anuncios}
        merged.update({key: value for key, value in archive_rows.items() if key not in merged})
        return BoardResult(
            board_url=board_url,
            anuncios=list(merged.values()),
            clicks=live.clicks + max(0, len(seen_pages) - 1),
            truncated=truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"rows": len(rows), "status": "ok"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
