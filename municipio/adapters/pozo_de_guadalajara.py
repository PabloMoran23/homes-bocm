"""Official notice boards for Pozo de Guadalajara."""
from __future__ import annotations

import hashlib
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


ARCHIVE_URL = "https://pozodeguadalajara.com/tablon-de-anuncios/"
OFFICIAL_HOST = "pozodeguadalajara.com"
MAX_PAGES = 100


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    # WordPress publishes ISO datetime values in <time datetime=...>.
    return value[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", value) else None


def parse_archive_page(document: str, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(document, "html.parser")
    rows: dict[str, dict] = {}
    for item in soup.select(".tablon__anuncio"):
        title_link = item.select_one(".tablon__titulo a[href]")
        if not title_link:
            continue
        title = title_link.get_text(" ", strip=True)
        notice_url = urljoin(page_url, title_link["href"])
        if urlparse(notice_url).hostname != OFFICIAL_HOST:
            continue
        identity = urlparse(notice_url).path.rstrip("/")
        date_el = item.select_one("time[datetime]")
        date = _iso(date_el.get("datetime")) if date_el else None
        attachments = []
        for link in item.select("a[href]"):
            href = urljoin(page_url, link["href"])
            if urlparse(href).hostname == OFFICIAL_HOST and "/descargas/tablon/" in urlparse(href).path:
                attachments.append({"titulo": link.get_text(" ", strip=True), "url": href})
        row = {
            "id": "pozo-web-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
            "fuente": "web_municipal",
            "titulo": title,
            "url": notice_url,
            "fecha_publicacion": date,
            "adjuntos": attachments,
            "archivo": attachments[0]["url"] if attachments else None,
        }
        rows[row["id"]] = row
    next_link = soup.select_one(".pagination a[rel='next'], .pagination .next a, a.next.page-numbers")
    if next_link and next_link.get("href"):
        return list(rows.values()), urljoin(page_url, next_link["href"])
    # Themes sometimes omit rel=next; follow explicit “Siguiente”.
    for link in soup.select(".pagination a[href], a.page-numbers[href]"):
        if link.get_text(" ", strip=True).lower() in {"siguiente", "»", "›"}:
            return list(rows.values()), urljoin(page_url, link["href"])
    return list(rows.values()), None


class PozoDeGuadalajaraAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        active = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-pozo-de-guadalajara/1.0"})
        rows: dict[str, dict] = {r["id"]: r for r in active.anuncios}
        url: str | None = ARCHIVE_URL
        seen: set[str] = set()
        pages = 0
        truncated = active.truncated
        while url:
            if url in seen or pages >= MAX_PAGES:
                truncated = True
                break
            seen.add(url)
            try:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                page_rows, next_url = parse_archive_page(response.text, response.url)
            except (requests.RequestException, ValueError):
                truncated = True
                break
            pages += 1
            for row in page_rows:
                # The e-sede preview document and municipal archive can show
                # the same item. Preserve both records as different source URLs.
                rows.setdefault(row["id"], row)
            if next_url and urlparse(next_url).hostname != OFFICIAL_HOST:
                truncated = True
                break
            url = next_url
        return BoardResult(board_url=board_url, anuncios=list(rows.values()),
                           clicks=active.clicks + pages, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(__import__("json").dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
