"""Read Ceclavín's public Gestiona board and the municipal website's archive."""
from __future__ import annotations

import re
import time
import unicodedata
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://ceclavin.sedelectronica.es/board/"
MUNICIPAL_ARCHIVE_URL = "https://www.ceclavin.es/tablon-de-anuncios/"
_DATE = re.compile(r"(\d{1,2})\s+([a-záéíóúñ]+)\s+(\d{4})", re.I)
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_ARCHIVE_PATH = "/tablon-de-anuncios/-/asset_publisher/mhQHI2oc3CU1/content/id/"


def _dedupe_key(row: dict[str, Any]) -> str:
    title = unicodedata.normalize("NFKD", str(row.get("titulo") or "").casefold())
    title = "".join(c for c in title if not unicodedata.combining(c))
    title = re.sub(r"[^a-z0-9]+", " ", title).strip()
    return f"{title}|{row.get('fecha_publicacion') or ''}"


def _iso_date(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = match.groups()
    number = _MONTHS.get(month.lower())
    if not number:
        return None
    try:
        return datetime(int(year), number, int(day)).date().isoformat()
    except ValueError:
        return None


def parse_archive_page(page: str, page_url: str = MUNICIPAL_ARCHIVE_URL) -> list[dict[str, Any]]:
    """Parse all entries exposed on one municipal Liferay archive page."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for link in soup.select("a.card-title[href]"):
        url = urljoin(page_url, unescape(link.get("href", "")))
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != "www.ceclavin.es" or _ARCHIVE_PATH not in parsed.path:
            continue
        match = re.search(re.escape(_ARCHIVE_PATH) + r"(\d+)", parsed.path)
        if not match:
            continue
        card = link.find_parent(class_="card") or link.parent
        title = link.get("title", "").removeprefix("Ir a ").strip()
        if not title:
            title = link.get_text(" ", strip=True)
        date_node = card.select_one(".card-metadata .date") if card else None
        date = _iso_date(date_node.get_text(" ", strip=True) if date_node else "")
        asset_id = match.group(1)
        row_id = f"ceclavin-municipal-archive-{asset_id}"
        rows.setdefault(row_id, {
            "id": row_id,
            "fuente": "tablón municipal de Ceclavín",
            "documento_id": asset_id,
            "url": url,
            "url_fuente": page_url,
            "titulo": title,
            "fecha_publicacion": date,
        })
    return list(rows.values())


def _next_archive_page(page: str, current_url: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    candidates = soup.select('a[rel~="next"][href], .taglib-page-iterator a[href], .lfr-pagination a[href]')
    for anchor in candidates:
        label = " ".join(anchor.get_text(" ", strip=True).lower().split())
        classes = " ".join(anchor.get("class", [])).lower()
        href = urljoin(current_url, anchor["href"])
        parsed = urlparse(href)
        if parsed.hostname != "www.ceclavin.es" or _ARCHIVE_PATH in parsed.path:
            continue
        if anchor.get("rel") == ["next"] or label in {"siguiente", "next", "›", "»", ">"} or "next" in classes:
            return href
    return None


def parse_detail_page(page: str, detail_url: str) -> dict[str, Any]:
    """Return source text and official attachment links from a mirror detail page."""
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one(".asset-full-content") or soup.select_one("article")
    links: dict[str, dict[str, str]] = {}
    if content:
        for anchor in content.select("a[href]"):
            target = urljoin(detail_url, unescape(anchor.get("href", "")))
            p = urlparse(target)
            if p.scheme not in {"http", "https"}:
                continue
            links.setdefault(target, {"titulo": anchor.get_text(" ", strip=True), "url": target})
    description = content.get_text(" ", strip=True) if content else ""
    return {"descripcion": description or None, "adjuntos": list(links.values())}


class CeclavinAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the official e-sede board plus the dedicated municipal archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-ceclavin/1.0")})
        timeout = float(self.config.get("timeout", 35))
        delay = float(self.config.get("request_delay_s", 0.1))
        primary = read_board(board_url, delay_s=delay, timeout=timeout)
        by_id = {row["id"]: dict(row) for row in primary.anuncios}
        truncated = primary.truncated
        visited: set[str] = set()
        listing_url: str | None = MUNICIPAL_ARCHIVE_URL
        archive_entries: dict[str, dict[str, Any]] = {}

        while listing_url:
            if listing_url in visited:
                truncated = True
                break
            visited.add(listing_url)
            try:
                response = session.get(listing_url, timeout=timeout)
                response.raise_for_status()
                if urlparse(response.url).hostname != "www.ceclavin.es":
                    raise ValueError(f"Unexpected municipal archive redirect: {response.url}")
                page = response.text
            except Exception:
                truncated = True
                break
            entries = parse_archive_page(page, response.url)
            if not entries:
                # The public archive currently has a verified empty-entry marker
                # only if the page itself says there are no results.
                if re.search(r"no (?:hay|se han encontrado) (?:anuncios|resultados)", BeautifulSoup(page, "html.parser").get_text(" ", strip=True), re.I):
                    break
                truncated = True
                break
            for entry in entries:
                archive_entries.setdefault(entry["id"], entry)
            next_url = _next_archive_page(page, response.url)
            if next_url and next_url in visited:
                truncated = True
                break
            listing_url = next_url

        # Detail pages expose the BOP document link and any body text. Keep the
        # listing row even when a detail request fails, but mark the union partial.
        for entry in archive_entries.values():
            try:
                response = session.get(entry["url"], timeout=timeout)
                response.raise_for_status()
                if urlparse(response.url).hostname != "www.ceclavin.es":
                    raise ValueError(f"Unexpected detail redirect: {response.url}")
                entry.update(parse_detail_page(response.text, response.url))
            except Exception:
                truncated = True
            if delay:
                time.sleep(delay)
            by_id.setdefault(entry["id"], entry)

        # A document can be mirrored in both official lists. Match exact
        # normalized title/date pairs and retain both provenance URLs.
        union: dict[str, dict[str, Any]] = {}
        for row in by_id.values():
            row.setdefault("fuente_original", "gestiona" if row.get("sede") == "ceclavin.sedelectronica.es" else "tablón municipal")
            key = _dedupe_key(row)
            if key not in union:
                union[key] = row
                continue
            previous = union[key]
            urls = set(previous.get("urls_adicionales", []))
            urls.add(str(row.get("url")))
            if previous.get("url"):
                urls.add(str(previous["url"]))
            previous["urls_adicionales"] = sorted(urls)
            attachments = {item.get("url"): item for item in previous.get("adjuntos", [])}
            attachments.update({item.get("url"): item for item in row.get("adjuntos", [])})
            if attachments:
                previous["adjuntos"] = list(attachments.values())

        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=primary.clicks + max(0, len(visited) - 1),
            truncated=truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified municipal planning inventory/feed; planning notices remain captured in anuncios")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
