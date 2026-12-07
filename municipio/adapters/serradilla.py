"""Serradilla's Gestiona board and the municipal site's BOP notice archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://www.serradilla.es/tablon-de-anuncios/"
ARCHIVE_HOST = "www.serradilla.es"
USER_AGENT = "homes-municipio-serradilla/1.0"
MAX_RESULTS = 100
MONTHS = {
    name: number for number, names in enumerate(
        ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"), 1
    ) for name in (names,)
}
MONTHS.update({"setiembre": 9})
_DATE = re.compile(r"\b(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s+(?:de\s+)?(\d{4})\b", re.I)
_BOP = re.compile(r"BOP-(\d{4})-(\d+)", re.I)
_ARCHIVE_ITEM = re.compile(r"/tablon-de-anuncios/-/asset_publisher/[^/]+/content/id/\d+")


def _iso_date(text: str) -> str | None:
    match = _DATE.search(text.lower())
    if not match:
        return None
    day, month, year = match.groups()
    try:
        return date(int(year), MONTHS[month], int(day)).isoformat()
    except (ValueError, KeyError):
        return None


def parse_archive_listing(html: str, page_url: str = ARCHIVE_URL) -> list[dict[str, str]]:
    """Return every municipal notice link on one official archive search page."""
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        title = anchor.get_text(" ", strip=True)
        if parsed.hostname != ARCHIVE_HOST or not _ARCHIVE_ITEM.search(parsed.path) or not title:
            continue
        key = parsed.path
        records.setdefault(key, {"title": title, "url": href})
    return list(records.values())


def parse_archive_detail(html: str, detail_url: str) -> dict[str, Any]:
    """Extract only values stated on a municipal archive detail page."""
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".asset-full-content") or soup.select_one(".journal-content-article")
    if content is None:
        raise ValueError(f"Municipal archive detail has no article body: {detail_url}")
    text = re.sub(r"\s+", " ", content.get_text(" ", strip=True)).strip()
    heading = content.select_one("h1, h2, h3")
    title = (heading.get_text(" ", strip=True) if heading else text)
    documented_date = _DATE.search(title.lower())
    if documented_date:
        title = title[:documented_date.start()].strip(" -:;|")
    else:
        title = re.split(r"\bEnlaces\b", title, maxsplit=1, flags=re.I)[0].strip(" -:;|")
    links: dict[str, dict[str, str]] = {}
    for anchor in content.select("a[href]"):
        url = urljoin(detail_url, anchor["href"])
        if urlparse(url).scheme not in {"http", "https"}:
            continue
        links.setdefault(url, {"titulo": anchor.get_text(" ", strip=True) or "Documento", "url": url})
    code = _BOP.search(text) or _BOP.search(title)
    if code:
        stable = f"serradilla-bop-{code.group(1)}-{int(code.group(2))}"
        expediente = f"BOP-{code.group(1)}-{int(code.group(2))}"
    else:
        stable = "serradilla-archivo-" + hashlib.sha256(detail_url.encode()).hexdigest()[:20]
        expediente = None
    return {
        "id": stable,
        "fuente": "archivo_municipal_bop",
        "sede": ARCHIVE_HOST,
        "titulo": title,
        "expediente": expediente,
        "url": detail_url,
        "source_url": detail_url,
        "fecha_publicacion": _iso_date(text),
        "descripcion": text,
        "adjuntos": list(links.values()),
    }


class SerradillaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://serradilla.sedelectronica.es")
        self.archive_pages_visited = 0

    @staticmethod
    def _fetch(url: str, params: dict[str, str] | None = None) -> str:
        response = requests.get(
            url, params=params, timeout=30,
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != ARCHIVE_HOST:
            raise ValueError(f"Unexpected municipal archive redirect: {response.url}")
        return response.text

    def _archive_records(self, now: date, fetch: Callable[..., str]) -> tuple[list[dict[str, Any]], bool]:
        """Read the archive's date-search pages; split any result at the 100-row cap."""
        self.archive_pages_visited = 0
        partial = False
        found: dict[str, dict[str, Any]] = {}
        # Search the complete date interval; recursively split result sets at
        # the portal's 100-item display cap instead of assuming a fixed archive age.
        pending = [(date(1900, 1, 1), now)]
        while pending:
            left, right = pending.pop(0)
            params = {"p_r_p_startDate": left.strftime("%d/%m/%Y"),
                      "p_r_p_endDate": right.strftime("%d/%m/%Y")}
            try:
                listing = fetch(ARCHIVE_URL, params)
                self.archive_pages_visited += 1
                entries = parse_archive_listing(listing, ARCHIVE_URL)
            except Exception:
                partial = True
                continue
            if len(entries) >= MAX_RESULTS:
                if left == right:
                    partial = True
                else:
                    mid = left + timedelta(days=(right - left).days // 2)
                    pending[0:0] = [(left, mid), (mid + timedelta(days=1), right)]
                continue
            for entry in entries:
                try:
                    detail = fetch(entry["url"], None)
                    self.archive_pages_visited += 1
                    record = parse_archive_detail(detail, entry["url"])
                    # The article title in the page is authoritative when available;
                    # otherwise retain the title from the linked archive card.
                    if not record.get("titulo"):
                        record["titulo"] = entry["title"]
                    found.setdefault(record["id"], record)
                except Exception:
                    partial = True
        return list(found.values()), partial

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        archived, archive_partial = self._archive_records(date.today(), self._fetch)
        records: dict[str, dict[str, Any]] = {item["id"]: item for item in board.anuncios}
        fingerprints = {
            (re.sub(r"\W+", " ", str(item.get("titulo", "")).casefold()).strip(),
             item.get("fecha_publicacion"))
            for item in records.values()
        }
        for item in archived:
            fingerprint = (re.sub(r"\W+", " ", str(item.get("titulo", "")).casefold()).strip(),
                           item.get("fecha_publicacion"))
            if fingerprint in fingerprints:
                continue
            fingerprints.add(fingerprint)
            records.setdefault(item["id"], item)
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=board.clicks + self.archive_pages_visited,
            truncated=board.truncated or archive_partial,
        )

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        result = self._write_empty(out_jsonl)
        result["reason"] = "No verified public licence register"
        return result

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        result = self._write_empty(out_jsonl)
        result["reason"] = "No verified public planning feed or current-project inventory"
        return result

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
