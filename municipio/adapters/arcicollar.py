"""Arcicóllar official planning and public notice sources."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SEDE_BOARD = "https://arcicollar.sedelectronica.es/board/"
TABLON_PAGE = "https://www.aytoarcicollar.es/tablon-de-anuncios/"
TABLON_CATEGORY = "https://www.aytoarcicollar.es/category/tablon-de-anuncios/"
OFFICIAL_HOST = "www.aytoarcicollar.es"


def _date(value: str) -> str | None:
    value = value.strip()
    for fmt in ("%b %d, %Y", "%B %d, %Y", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_wordpress_page(document: str, page_url: str) -> tuple[list[dict], list[str]]:
    """Parse one official municipal archive page without subject filters."""
    soup = BeautifulSoup(document, "html.parser")
    found = {}
    for article in soup.select("article.et_pb_post"):
        link = article.select_one("h2.entry-title a[href]")
        if not link:
            continue
        url = urljoin(page_url, link["href"])
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != OFFICIAL_HOST or not parsed.path.startswith("/tablon-de-anuncios/"):
            continue
        title = link.get_text(" ", strip=True)
        if not title:
            continue
        meta = article.select_one(".published, time[datetime]")
        date = _date(meta.get("datetime", "") if meta else "") or (_date(meta.get_text(" ", strip=True)) if meta else None)
        summary = article.select_one(".post-content-inner, .entry-content")
        description = summary.get_text(" ", strip=True) if summary else ""
        attachments = [urljoin(url, a["href"]) for a in article.select("a[href]")
                       if urlparse(urljoin(url, a["href"])).scheme in ("http", "https")]
        ident = "arcicollar-web-" + hashlib.sha256(url.encode()).hexdigest()[:24]
        found[ident] = {"id": ident, "fuente": "web_municipal_tablon", "url": url,
                        "source_url": page_url, "titulo": title, "fecha_publicacion": date,
                        "categoria": "Tablón de anuncios", "descripcion": description,
                        "adjuntos": list(dict.fromkeys(attachments))}
    next_pages = []
    for a in soup.select(".pagination a[href], .wp-pagenavi a[href], a.page-numbers[href]"):
        href = urljoin(page_url, a["href"])
        if urlparse(href).hostname == OFFICIAL_HOST and urlparse(href).path.startswith(urlparse(page_url).path.rstrip("/") + "/page/"):
            next_pages.append(href)
    return list(found.values()), list(dict.fromkeys(next_pages))


def read_wordpress_archive(start_url: str, *, get=requests.get, max_pages: int = 100) -> BoardResult:
    rows = {}
    pending = [start_url]
    seen = set()
    truncated = False
    while pending:
        url = pending.pop(0)
        if url in seen:
            truncated = True
            break
        if len(seen) >= max_pages:
            truncated = True
            break
        seen.add(url)
        response = get(url, timeout=30, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != OFFICIAL_HOST:
            truncated = True
            continue
        records, next_pages = parse_wordpress_page(response.text, url)
        if not records and not next_pages:
            truncated = True
        for row in records:
            rows.setdefault(row["id"], row)
        pending.extend(link for link in next_pages if link not in seen and link not in pending)
    return BoardResult(start_url, list(rows.values()), max(0, len(seen)-1), truncated)


class ArcicollarAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        sources = [SEDE_BOARD, TABLON_PAGE, TABLON_CATEGORY]
        combined = {}
        clicks = 0
        truncated = False
        for source in sources:
            try:
                result = read_board(source) if "sedelectronica.es" in source else read_wordpress_archive(source)
                clicks += result.clicks
                truncated = truncated or result.truncated
                for row in result.anuncios:
                    combined.setdefault(row["id"], row)
            except Exception:
                truncated = True
        if not combined:
            raise RuntimeError("No se pudo leer ninguna fuente oficial de anuncios de Arcicóllar")
        return BoardResult(board_url, list(combined.values()), clicks, truncated)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público fiable de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un feed oficial de planeamiento; publicaciones puntuales están en el tablón general"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
