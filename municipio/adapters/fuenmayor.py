"""Fuenmayor municipal notices from its Gestiona board and official Bandos list."""
from __future__ import annotations

import hashlib
import re
import time
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board
from municipio.http import fetch_text


BANDOS_URL = "https://fuenmayor.org/index.php/ayuntamiento/bandos"
ORDENANZAS_URL = (
    "https://www.larioja.org/portal-ayuntamientos/es/"
    "5_informacion-economico-financiera-6_ordenanzas/"
    "ordenanzas-municipales-2026/informacion/fuenmayor"
)
MAX_BANDOS_PAGES = 50
USER_AGENT = "homes-municipio-anuncios/1.0"


def _absolute_links(article: BeautifulSoup, page_url: str) -> list[dict[str, str]]:
    links: dict[str, dict[str, str]] = {}
    for anchor in article.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        if parsed.scheme not in {"http", "https"}:
            continue
        if parsed.hostname not in {"fuenmayor.org", "www.fuenmayor.org"}:
            continue
        if not ("/images/" in parsed.path or parsed.path.lower().endswith((
            ".pdf", ".doc", ".docx", ".odt", ".jpg", ".jpeg", ".png", ".gif"
        ))):
            continue
        title = anchor.get_text(" ", strip=True)
        links.setdefault(href, {"titulo": title, "url": href})
    return list(links.values())


def parse_bandos_page(page: str, page_url: str = BANDOS_URL) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse one official Bandos listing page and expose its next page links."""
    soup = BeautifulSoup(page, "html.parser")
    articles = soup.select("article.item[itemscope]")
    records: list[dict[str, Any]] = []
    for article in articles:
        title_tag = article.select_one('[itemprop="name"]')
        title = title_tag.get_text(" ", strip=True) if title_tag else ""
        source_link = article.select_one('a[itemprop="url"][href]')
        if not source_link:
            source_link = article.select_one("h2 a[href]")
        if not title or not source_link:
            continue
        url = urljoin(page_url, source_link["href"])
        if urlparse(url).hostname not in {"fuenmayor.org", "www.fuenmayor.org"}:
            continue
        body = article.select_one('[itemprop="articleBody"]') or article
        date = None
        date_tag = article.select_one("time[datetime]")
        if date_tag:
            candidate = date_tag.get("datetime", "")[:10]
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", candidate):
                try:
                    date.fromisoformat(candidate)
                    date = candidate
                except ValueError:
                    date = None
        attachments = _absolute_links(body, page_url)
        identity = urlparse(url)._replace(query="", fragment="").geturl()
        records.append({
            "id": "fuenmayor-bando-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
            "origen_fuente": "fuenmayor_bandos",
            "sede": "fuenmayor.org",
            "documento_id": None,
            "url": identity,
            "titulo": title,
            "fecha_publicacion": date,
            "categoria": "Bandos",
            "descripcion": body.get_text(" ", strip=True),
            "adjuntos": attachments,
        })

    next_pages: list[str] = []
    for anchor in soup.select(".pagination a[href], a[rel~='next'][href]"):
        label = anchor.get_text(" ", strip=True).lower()
        classes = " ".join(anchor.get("class", [])).lower()
        if "next" in classes or label in {"siguiente", "next", "›", ">"}:
            next_pages.append(urljoin(page_url, anchor["href"]))
    return records, list(dict.fromkeys(next_pages))


class FuenmayorAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the Gestiona board and the municipal Bandos publication list."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        by_id = {
            row["id"]: {**row, "origen_fuente": "fuenmayor_gestiona"}
            for row in board.anuncios
        }
        pending = [BANDOS_URL]
        seen: set[str] = set()
        bandos_pages = 0
        truncated = board.truncated
        while pending and bandos_pages < MAX_BANDOS_PAGES:
            page_url = pending.pop(0)
            if page_url in seen:
                truncated = True
                break
            seen.add(page_url)
            bandos_pages += 1
            try:
                response = fetch_text(Request(page_url, headers={"User-Agent": USER_AGENT}), timeout=45)
            except Exception:
                truncated = True
                break
            records, next_pages = parse_bandos_page(response, page_url)
            if not records:
                # This source currently has a visible post. If markup changes
                # or an empty response appears, do not claim a complete read.
                truncated = True
                break
            for record in records:
                by_id.setdefault(record["id"], record)
            for next_page in next_pages:
                if next_page in seen or next_page in pending:
                    truncated = True
                else:
                    pending.append(next_page)
            if pending and bandos_pages >= MAX_BANDOS_PAGES:
                truncated = True
            if pending:
                time.sleep(0.2)
        # Fuenmayor links this municipality-specific ordinances catalogue from
        # its official site. It is a distinct publication archive; do not call
        # the union complete when the archive denies access or changes format.
        ordinance_pages = 0
        try:
            fetch_text(Request(ORDENANZAS_URL, headers={"User-Agent": USER_AGENT}), timeout=45)
            ordinance_pages = 1
            truncated = True  # No stable readable listing parser is verified.
        except Exception:
            ordinance_pages = 1
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=board.clicks + bandos_pages + ordinance_pages,
            truncated=truncated,
        )

    @staticmethod
    def _empty(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "disabled": True}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
