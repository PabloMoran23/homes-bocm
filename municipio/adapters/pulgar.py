"""Lectura pública del archivo de publicaciones del Ayuntamiento de Pulgar."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://www.ayuntamientopulgar.es/blog/"
USER_AGENT = "homes-municipio-pulgar/1.0 (public municipal archive reader)"


def _iso_date(value: str) -> str | None:
    value = value.strip()
    for pattern in (r"(\d{1,2})/(\d{1,2})/(\d{4})", r"(\d{1,2})-(\d{1,2})-(\d{4})"):
        match = re.search(pattern, value)
        if match:
            day, month, year = map(int, match.groups())
            try:
                from datetime import date
                return date(year, month, day).isoformat()
            except ValueError:
                return None
    match = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", value)
    if match:
        return match.group(0)
    months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
              "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
              "octubre": 10, "noviembre": 11, "diciembre": 12}
    match = re.search(r"\b(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})\b", value, re.I)
    if not match:
        match = re.search(r"\b(\d{1,2})\s+([a-záéíóú]+),?\s+(\d{4})\b", value, re.I)
    if match:
        day, month_name, year = match.groups()
        month = months.get(month_name.lower())
        if month:
            try:
                from datetime import date
                return date(int(year), month, int(day)).isoformat()
            except ValueError:
                pass
    return None


def parse_archive(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse WordPress-style municipal archive posts and its next-page link."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    cards = soup.select("article, .post, .type-post")
    for card in cards:
        heading = card.select_one("h1 a[href], h2 a[href], h3 a[href], .entry-title a[href]")
        if heading is None:
            heading = card.select_one("a[href]")
        if heading is None:
            continue
        title = heading.get_text(" ", strip=True)
        target = urljoin(page_url, heading.get("href", ""))
        if not title or urlparse(target).scheme not in ("http", "https"):
            continue
        date_el = card.select_one("time[datetime], .date_label, .date, .entry-date, .post-date")
        date_text = (date_el.get("datetime") or date_el.get_text(" ", strip=True)) if date_el else ""
        date_iso = _iso_date(date_text)
        description_el = card.select_one(".entry-summary, .entry-content, .excerpt, .post-excerpt")
        description = description_el.get_text(" ", strip=True) if description_el else ""
        attachments = [urljoin(page_url, a["href"]) for a in card.select("a[href]")
                       if re.search(r"\.(pdf|docx?|xlsx?|odt|rtf)(?:$|[?#])", a["href"], re.I)]
        identity = hashlib.sha256(target.encode("utf-8")).hexdigest()[:24]
        rec: dict[str, Any] = {
            "id": f"pulgar-web-{identity}", "fuente": "web_municipal", "url": target,
            "titulo": title, "fecha_publicacion": date_iso,
            "categoria": ", ".join(c[9:] for c in card.get("class", [])
                                      if c.startswith("category-") and not c[9:].isdigit()) or None,
            "descripcion": description or None, "adjuntos": list(dict.fromkeys(attachments)),
        }
        records[rec["id"]] = rec
    next_link = soup.select_one("a[rel~=next][href], .nav-next a[href], a.next.page-numbers[href], a.next_page[href]")
    next_url = urljoin(page_url, next_link["href"]) if next_link else None
    return list(records.values()), next_url


def read_archive(board_url: str, *, fetch: Callable[[str], str] | None = None,
                 max_pages: int = 100) -> BoardResult:
    """Read every available archive page, deduplicating by stable article URL."""
    if fetch is None:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        def fetch(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(board_url).hostname:
                raise ValueError(f"Unexpected archive redirect: {response.url}")
            return response.text
    current = board_url
    visited: set[str] = set()
    records: dict[str, dict[str, Any]] = {}
    truncated = False
    while current:
        if current in visited or len(visited) >= max_pages:
            truncated = True
            break
        visited.add(current)
        try:
            page = fetch(current)
        except Exception:
            if not records:
                raise
            truncated = True
            break
        rows, next_url = parse_archive(page, current)
        for row in rows:
            records.setdefault(row["id"], row)
        if not rows:
            if not records:
                raise ValueError(f"No municipal archive articles found at {current}")
            # A normal WordPress archive can be empty, but a page that advertises
            # pagination and contains no posts is an incomplete read.
            if next_url:
                truncated = True
            break
        if next_url in visited:
            truncated = True
            break
        current = next_url
    return BoardResult(board_url=board_url, anuncios=list(records.values()),
                       clicks=max(0, len(visited) - 1), truncated=truncated)


class PulgarAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_archive(board_url)

    # This task configures only the announcement capture; the normal project
    # output is explicitly disabled because no municipal planning feed is verified.
    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No reliable municipal planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
