"""Public notice capture for Gallur's official electronic and web boards."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE = "https://gallur.es/categoria/tablon-municipal/"
HEADERS = {"User-Agent": "homes-municipio-gallur/1.0 (public notice reader)"}


def _iso_date(raw: str) -> str | None:
    raw = re.sub(r"\s+", " ", raw.strip().lower())
    months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
              "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
              "octubre": 10, "noviembre": 11, "diciembre": 12}
    m = re.search(r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})", raw)
    if not m or m.group(2) not in months:
        return None
    try:
        return datetime(int(m.group(3)), months[m.group(2)], int(m.group(1))).date().isoformat()
    except ValueError:
        return None


def parse_archive_page(page: str, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for article in soup.select("article.category-tablon-municipal"):
        link = article.select_one(".entry-title a[href]") or article.select_one("h2 a[href]")
        if not link:
            continue
        url = urljoin(page_url, link["href"])
        if urlparse(url).hostname not in {"gallur.es", "www.gallur.es"}:
            continue
        title = link.get_text(" ", strip=True)
        date_el = article.select_one("time[datetime], .posted-on")
        date = None
        if date_el:
            date = _iso_date(date_el.get("datetime", "")) or _iso_date(date_el.get_text(" ", strip=True))
        summary = article.select_one(".entry-summary, .entry-content")
        description = summary.get_text(" ", strip=True) if summary else ""
        post_id = next((re.sub(r"\D", "", c) for c in article.get("class", []) if c.startswith("post-")), "")
        stable_key = post_id or url.rstrip("/").rsplit("/", 1)[-1]
        rid = "gallur-web-" + hashlib.sha256(stable_key.encode()).hexdigest()[:20]
        records.append({
            "id": rid, "fuente": "web_municipal", "sede": "gallur.es",
            "fuente_captura": "archivo_tablon_municipal",
            "documento_id": post_id or None, "url": url, "source_url": page_url,
            "titulo": title, "fecha_publicacion": date, "categoria": "Tablón Municipal",
            "descripcion": description,
        })
    nxt = soup.select_one("a.next.page-numbers[href]") or soup.select_one("a.next[href]")
    return records, urljoin(page_url, nxt["href"]) if nxt else None


class GallurAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona's session-aware Wicket pagination is handled by the shared reader.
        shared = read_board(board_url)
        rows = {r["id"]: {**r, "fuente_captura": "sede_gestiona"} for r in shared.anuncios}
        visited: set[str] = set()
        current: str | None = ARCHIVE
        pages = 0
        truncated = shared.truncated
        session = requests.Session()
        while current:
            if current in visited:
                truncated = True
                break
            visited.add(current)
            try:
                response = session.get(current, headers=HEADERS, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname not in {"gallur.es", "www.gallur.es"}:
                    truncated = True
                    break
                page_rows, next_url = parse_archive_page(response.text, response.url)
            except (requests.RequestException, ValueError):
                truncated = True
                break
            if not page_rows:
                truncated = True  # an unexpected empty page cannot prove archive completion
                break
            pages += 1
            for row in page_rows:
                try:
                    detail = session.get(row["url"], headers=HEADERS, timeout=30)
                    detail.raise_for_status()
                    if urlparse(detail.url).hostname not in {"gallur.es", "www.gallur.es"}:
                        raise ValueError("unexpected notice redirect")
                    detail_soup = BeautifulSoup(detail.text, "html.parser")
                    attachments = {}
                    for anchor in detail_soup.select("article a[href]"):
                        href = urljoin(detail.url, anchor["href"])
                        path = urlparse(href).path.lower()
                        if re.search(r"\.(pdf|docx?|xlsx?|odt|ods|zip)(?:$|\?)", path) or "/wp-content/uploads/" in path:
                            attachments[href] = {"titulo": anchor.get_text(" ", strip=True), "url": href}
                    if attachments:
                        row["adjuntos"] = list(attachments.values())
                except (requests.RequestException, ValueError):
                    truncated = True
                rows.setdefault(row["id"], row)
            current = next_url
        return BoardResult(board_url=board_url, anuncios=list(rows.values()),
                           clicks=shared.clicks + pages, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
