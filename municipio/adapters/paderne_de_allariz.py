"""Public municipal notice capture for Paderne de Allariz."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BANDOS_URL = "https://padernedeallariz.net/category/bandos/"
OFFICIAL_PAGE = "https://padernedeallariz.net/bandos/"
HOST = "padernedeallariz.net"
HEADERS = {"User-Agent": "homes-municipio-anuncios/1.0"}


def parse_bandos_page(page: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse all posts and the next archive page, without subject filtering."""
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for article in soup.select("article"):
        link = article.select_one("h2.entry-title a[href], h3.entry-title a[href]")
        if not link:
            continue
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if parsed.hostname != HOST:
            continue
        title = link.get_text(" ", strip=True)
        if not title:
            continue
        time_tag = article.select_one("time[datetime]")
        date = None
        if time_tag:
            try:
                date = datetime.fromisoformat(time_tag["datetime"].replace("Z", "+00:00")).date().isoformat()
            except (TypeError, ValueError):
                pass
        summary = article.select_one(".entry-content, .entry-summary")
        content = summary.get_text(" ", strip=True) if summary else ""
        attachments = []
        for a in (summary or article).select("a[href]"):
            href = urljoin(target, a["href"])
            if urlparse(href).hostname == HOST and re.search(r"\.(pdf|docx?|odt|xlsx?)(?:$|\?)", href, re.I):
                attachments.append({"titulo": a.get_text(" ", strip=True), "url": href})
        key = "paderne-bando-" + hashlib.sha256(target.split("?")[0].encode()).hexdigest()[:24]
        rows.append({"id": key, "fuente": "web_municipal_bandos", "sede": HOST,
                     "url": target.split("?")[0], "titulo": title,
                     "fecha_publicacion": date, "descripcion": content or None,
                     "categoria": "Bandos", "adjuntos": attachments})
    next_link = soup.select_one(".nav-links a.next, a.next.page-numbers")
    if not next_link:
        for a in soup.select("a[href]"):
            if a.get_text(" ", strip=True) in {"→", "Siguiente", "Next"}:
                next_link = a
                break
    return rows, urljoin(page_url, next_link["href"]) if next_link and next_link.get("href") else None


class PaderneDeAllarizAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        records: dict[str, dict] = {}
        truncated = False
        clicks = 0
        # The e-sede is Gestiona; the shared reader preserves its catalogue metadata.
        try:
            result = read_board(board_url)
            records.update((row["id"], row) for row in result.anuncios)
            clicks += result.clicks
            truncated |= result.truncated
        except Exception:
            truncated = True
        # The official municipal website maintains an additional public Bandos archive.
        url = BANDOS_URL
        seen = set()
        for _ in range(100):
            if url in seen:
                truncated = True
                break
            seen.add(url)
            try:
                response = requests.get(url, timeout=30, headers=HEADERS)
                response.raise_for_status()
                if urlparse(response.url).hostname != HOST:
                    truncated = True
                    break
                rows, next_url = parse_bandos_page(response.text, response.url)
            except Exception:
                truncated = True
                break
            if not rows:
                # No posts on a page is a valid archive end only if there is no next link.
                if next_url:
                    truncated = True
                break
            for row in rows:
                records.setdefault(row["id"], row)
            clicks += 1
            if not next_url:
                break
            url = next_url
        else:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl):
        raise NotImplementedError("No se ha verificado un inventario municipal de planeamiento")
    def update_proyectos(self, out_jsonl, state_path):
        raise NotImplementedError("No se ha verificado un inventario municipal de planeamiento")
    def backfill_licencias(self, out_jsonl):
        raise NotImplementedError("Licencias desactivadas")
    def update_licencias(self, out_jsonl, state_path):
        raise NotImplementedError("Licencias desactivadas")
