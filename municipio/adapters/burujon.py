"""Capture the municipal announcement archive and its official Gestiona mirror."""
from __future__ import annotations

import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://burujon.es/category/ayuntamiento/"
SEDE_BOARD_URL = "https://burujon.sedelectronica.es/board/"
SITE_HOST = "burujon.es"
USER_AGENT = "homes-municipio-burujon/1.0"
MAX_ARCHIVE_PAGES = 20
MAX_DETAIL_PAGES = 500
_DATE = re.compile(r"\b(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})\b", re.I)
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _canonical(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path.rstrip("/")
    if not Path(path).suffix:
        path += "/"
    return urlunparse((parsed.scheme, parsed.netloc.lower(), path, "", "", ""))


def _iso_date(raw: str | None) -> str | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw[:10]).isoformat()
    except ValueError:
        pass
    match = _DATE.search(raw)
    if not match:
        return None
    day, month, year = match.groups()
    month_num = _MONTHS.get(month.lower())
    if not month_num:
        return None
    try:
        return date(int(year), month_num, int(day)).isoformat()
    except ValueError:
        return None


def parse_archive(html: str, archive_url: str = ARCHIVE_URL) -> tuple[list[dict], str | None]:
    """Parse one official WordPress Ayuntamiento archive page and its next page."""
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict] = {}
    for article in soup.select("article"):
        title_link = article.select_one(".entry-title a[href], h1 a[href], h2 a[href], h3 a[href]")
        if not title_link:
            continue
        url = _canonical(urljoin(archive_url, title_link["href"]))
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != SITE_HOST:
            continue
        title = title_link.get_text(" ", strip=True)
        if not title:
            continue
        time_node = article.select_one("time[datetime]")
        date_text = time_node.get("datetime") if time_node else None
        if not date_text:
            date_node = article.select_one(".entry-date, .posted-on, .date")
            date_text = date_node.get_text(" ", strip=True) if date_node else None
        category_links = [a.get_text(" ", strip=True) for a in article.select(".cat-links a, a[rel='category tag']")]
        excerpt = article.select_one(".entry-summary, .entry-content, .excerpt")
        description = excerpt.get_text(" ", strip=True) if excerpt else None
        identifier = "burujon-web-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
        row = {
            "id": identifier,
            "fuente": "web_municipal_burujon",
            "url": url,
            "titulo": title,
            "fecha_publicacion": _iso_date(date_text),
            "categoria": ", ".join(category_links) if category_links else "Ayuntamiento",
            "descripcion": description or None,
            "archivo_url": url,
            "adjuntos": [],
        }
        records.setdefault(identifier, row)

    next_url = None
    next_link = soup.select_one("a.next, a[rel='next'], .nav-links a.next")
    if next_link and next_link.get("href"):
        candidate = urljoin(archive_url, next_link["href"])
        if urlparse(candidate).hostname == SITE_HOST:
            next_url = _canonical(candidate)
    if next_url is None:
        # Some WordPress themes expose numbered pages without rel=next. Follow
        # the lowest numbered page after the current page so no archive segment
        # is skipped.
        current_match = re.search(r"/page/(\d+)/?", urlparse(archive_url).path)
        current_page = int(current_match.group(1)) if current_match else 1
        candidates = []
        for anchor in soup.select("a.page-numbers[href]"):
            href = urljoin(archive_url, anchor["href"])
            match = re.search(r"/page/(\d+)/?", urlparse(href).path)
            if (match and int(match.group(1)) > current_page
                    and urlparse(href).hostname == SITE_HOST):
                candidates.append((int(match.group(1)), href))
        if candidates:
            next_url = _canonical(min(candidates)[1])
    return list(records.values()), next_url


def enrich_detail(row: dict, html: str) -> dict:
    """Add verbatim article description, source category and published attachments."""
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".entry-content")
    if content:
        row["descripcion"] = content.get_text(" ", strip=True) or row.get("descripcion")
        attachments = {}
        for anchor in content.select("a[href]"):
            target = urljoin(row["url"], anchor["href"])
            parsed = urlparse(target)
            if parsed.scheme not in {"http", "https"}:
                continue
            label = anchor.get_text(" ", strip=True)
            suffix = Path(parsed.path).suffix.lower()
            if suffix in {".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".zip"} or "descarga" in label.lower():
                target = _canonical(target)
                attachments.setdefault(target, {"titulo": label or Path(parsed.path).name, "url": target})
        row["adjuntos"] = list(attachments.values())
        row["attachment_links"] = [item["url"] for item in row["adjuntos"]]
    categories = [a.get_text(" ", strip=True) for a in soup.select(".cat-links a, a[rel='category tag']")]
    if categories:
        row["categoria"] = ", ".join(dict.fromkeys(categories))
    text = content.get_text(" ", strip=True) if content else ""
    expediente = re.search(r"\b(?:expediente|expte\.?|n[úu]m(?:ero)?\s+de\s+expediente)\s*[:nº.\-]*\s*([\w./-]+)", text, re.I)
    if expediente:
        row["expediente"] = expediente.group(1).rstrip(".,;")
    row["descripcion"] = text or row.get("descripcion")
    return row


class BurujonAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the municipal notice archive and its exposed official board mirrors."""

    ARCHIVE_URL = ARCHIVE_URL
    SEDE_BOARD_URL = SEDE_BOARD_URL

    def _get(self, session: requests.Session, url: str) -> str:
        response = session.get(url, timeout=15, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        response.raise_for_status()
        if urlparse(response.url).hostname != SITE_HOST:
            raise ValueError(f"Unexpected redirect while reading {url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        records: dict[str, dict] = {}
        source_urls: set[str] = set()
        visited: set[str] = set()
        url: str | None = _canonical(board_url)
        truncated = False
        archive_pages = 0
        detail_urls: list[str] = []
        while url and archive_pages < MAX_ARCHIVE_PAGES:
            if url in visited:
                truncated = True
                break
            visited.add(url)
            try:
                html = self._get(session, url)
            except (requests.RequestException, ValueError):
                truncated = True
                break
            rows, next_url = parse_archive(html, url)
            if not rows:
                # An unrecognized/empty response does not prove that the board
                # itself is empty; retain other sources and mark a coverage gap.
                truncated = True
                break
            for row in rows:
                if row["url"] in source_urls:
                    continue
                records[row["url"]] = row
                source_urls.add(row["url"])
                detail_urls.append(row["url"])
            archive_pages += 1
            url = next_url
            if url:
                time.sleep(0.15)
        if url:
            truncated = True

        if len(detail_urls) > MAX_DETAIL_PAGES:
            detail_urls = detail_urls[:MAX_DETAIL_PAGES]
            truncated = True
        def fetch_detail(detail_url: str):
            try:
                html = self._get(requests.Session(), detail_url)
                return detail_url, html, False
            except (requests.RequestException, ValueError):
                return detail_url, None, True

        # Fetch details in a bounded pool. This keeps live capture feasible while
        # retaining source order and independent read-only HTTP sessions.
        with ThreadPoolExecutor(max_workers=6) as pool:
            for detail_url, detail_html, failed in pool.map(fetch_detail, detail_urls):
                if failed or detail_html is None:
                    truncated = True
                    continue
                records[detail_url] = enrich_detail(records[detail_url], detail_html)

        # This is the official Gestiona mirror linked by the earlier municipal
        # sede. The shared reader validates an explicitly empty table and pages
        # it when notices are present.
        sede_url = str(self.config.get("sede_board_url") or SEDE_BOARD_URL)
        sede_clicks = 0
        try:
            sede = read_board(sede_url, delay_s=0)
            sede_clicks = sede.clicks
            for row in sede.anuncios:
                source_url = row.get("url")
                if source_url and source_url in source_urls:
                    continue
                key = row.get("id", json.dumps(row, sort_keys=True))
                records.setdefault(key, row)
                if source_url:
                    source_urls.add(source_url)
            truncated = truncated or sede.truncated
        except Exception:
            # Keep the municipal archive union while flagging the unavailable
            # mirror; a failed mirror must never make this look complete.
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=max(0, archive_pages - 1) + sede_clicks,
            truncated=truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return _write_empty(out_jsonl, "No verified public planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return _write_empty(out_jsonl, "Licence capture disabled")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)


def _write_empty(out_jsonl: Path, reason: str) -> dict:
    output = Path(out_jsonl)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("", encoding="utf-8")
    return {"count": 0, "disabled": True, "reason": reason}
