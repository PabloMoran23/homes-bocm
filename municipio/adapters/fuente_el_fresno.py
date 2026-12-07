"""Official notice sources for Fuente el Fresno.

The active electronic notice board uses the shared Gestiona reader. The
municipal website also exposes a paginated archive under “Bando informativo”;
all archive entries are captured without topic filters when accessible.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://fuenteelfresno.es/bando-informativo/"
ALLOWED_HOSTS = {"fuenteelfresno.es", "www.fuenteelfresno.es"}
USER_AGENT = "homes-municipio-fuente-el-fresno/1.0"


def parse_archive_page(document: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse one official WordPress archive page and return records + next URL."""
    soup = BeautifulSoup(document, "html.parser")
    records = {}
    for article in soup.select("article, .post"):
        anchor = article.select_one("h1 a[href], h2 a[href], h3 a[href], .entry-title a[href]")
        if not anchor:
            continue
        url = urljoin(page_url, anchor.get("href", "")).split("#", 1)[0]
        if urlparse(url).hostname not in ALLOWED_HOSTS:
            continue
        title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        time_tag = article.select_one("time[datetime]")
        date = (time_tag.get("datetime", "")[:10] if time_tag else None)
        docs = []
        for link in article.select("a[href]"):
            target = urljoin(page_url, link["href"])
            if urlparse(target).hostname in ALLOWED_HOSTS and target.lower().split("?", 1)[0].endswith((".pdf", ".doc", ".docx", ".odt")):
                docs.append({"titulo": link.get_text(" ", strip=True) or title, "url": target})
        identity = hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]
        records[url] = {
            "id": f"fuente-fresno-web-{identity}",
            "fuente": "web_municipal_bando_informativo",
            "url": url,
            "titulo": title,
            "fecha_publicacion": date,
            "adjuntos": docs,
            "archivo_url": page_url,
        }
    next_url = None
    for link in soup.select('a[rel="next"][href], .nav-previous a[href], a[href]'):
        label = link.get_text(" ", strip=True).lower()
        if link.get("rel") == ["next"] or label in {"← anterior", "anterior", "entradas anteriores", "older posts"}:
            candidate = urljoin(page_url, link["href"])
            if urlparse(candidate).hostname in ALLOWED_HOSTS and candidate != page_url:
                next_url = candidate
                break
    return list(records.values()), next_url


class FuenteElFresnoAyuntamientoAdapter(AyuntamientoAdapter):
    """Gestiona notices plus the public municipal archive when reachable."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        by_url = {row.get("url"): row for row in board.anuncios}
        by_id = {row["id"]: row for row in board.anuncios}
        truncated = board.truncated
        visited = set()
        next_url = ARCHIVE_URL
        pages = 0
        while next_url and pages < 100:
            if next_url in visited:
                truncated = True
                break
            visited.add(next_url)
            try:
                response = requests.get(next_url, timeout=30, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                if urlparse(response.url).hostname not in ALLOWED_HOSTS:
                    truncated = True
                    break
            except requests.RequestException:
                truncated = True
                break
            rows, following = parse_archive_page(response.text, response.url)
            if not rows:
                # An empty archive page cannot prove that the archive is empty.
                truncated = True
                break
            for row in rows:
                if row.get("url") not in by_url:
                    by_url[row["url"]] = row
                    by_id.setdefault(row["id"], row)
            pages += 1
            next_url = following
        if next_url and pages >= 100:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=board.clicks + pages, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path):
        raise NotImplementedError("No se ha verificado un registro público de licencias")

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        raise NotImplementedError("No se ha verificado un registro público de licencias")

    def backfill_proyectos(self, out_jsonl: Path):
        raise NotImplementedError("No se ha verificado un feed público de planeamiento")

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        raise NotImplementedError("No se ha verificado un feed público de planeamiento")
