"""Capture the official Segura municipal employment-notice archive.

Segura's public site exposes this dedicated archive, but no universal e-board
index was found. Results are therefore explicitly marked truncated until the
municipality exposes a complete public archive for its other notice subjects.
"""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

OFFICIAL_HOST = "www.segura.eus"
EMPLOYMENT_ARCHIVE = "https://www.segura.eus/eu/atala/lan-eskaintzak"
USER_AGENT = "homes-municipio-anuncios/1.0"
_DATE = re.compile(r"(?<!\d)(\d{4})[-./](\d{1,2})[-./](\d{1,2})(?!\d)")


def _iso_date(text: str) -> str | None:
    match = _DATE.search(text)
    if not match:
        return None
    try:
        return date(*(int(part) for part in match.groups())).isoformat()
    except ValueError:
        return None


def _official(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.hostname == OFFICIAL_HOST


def parse_index(html: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse employment notice links and an optional next-page link."""
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict] = {}
    for link in soup.select("a[href]"):
        title = link.get_text(" ", strip=True)
        target = urljoin(page_url, link.get("href", ""))
        if not title or not _official(target) or "/eu/orria/" not in urlparse(target).path:
            continue
        # Notice pages are nested in the employment archive's submenu. Ignore
        # unrelated links in the site's global menu.
        if "iragarki" not in title.lower() and not any(
            word in title.lower() for word in ("plantilla organikoa", "peoi baten kontratazioa", "hautaketa prozesu")
        ):
            continue
        canonical = target.rstrip("/")
        key = "segura-notice-" + hashlib.sha256(canonical.encode()).hexdigest()[:20]
        records.setdefault(key, {
            "id": key,
            "fuente": "segura_web_municipal",
            "sede": OFFICIAL_HOST,
            "url": canonical,
            "titulo": title,
            "categoria": "Lan eskaintza orokorra",
            "procedimiento": None,
            "fecha_publicacion": _iso_date(title),
            "expediente": None,
            "descripcion": None,
            "adjuntos": [],
        })
    next_url = None
    for link in soup.select("a[rel~=next], a[href]"):
        label = link.get_text(" ", strip=True).lower()
        if link.get("rel") == ["next"] or label in {"hurrengoa", "siguiente", "next", "»", "›"}:
            candidate = urljoin(page_url, link.get("href", ""))
            if _official(candidate) and candidate != page_url:
                next_url = candidate
                break
    return list(records.values()), next_url


def parse_notice(html: str, page_url: str, title_hint: str = "") -> dict:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".container-background.content") or soup.select_one("main")
    heading = content.select_one("h1, h2") if content else soup.select_one("h1, h2")
    title = heading.get_text(" ", strip=True) if heading else title_hint
    # This CMS also assigns `.content` to the global navigation. Prefer the
    # article's content container and remove its sidebar before extracting text.
    article = content.select_one(".main-block") if content else None
    if article is None:
        article = content
    text = article.get_text(" ", strip=True) if article else ""
    attachments: dict[str, dict] = {}
    for link in (content or soup).select("a[href]"):
        target = urljoin(page_url, link.get("href", ""))
        if _official(target) and "/files/" in urlparse(target).path:
            attachments.setdefault(target, {"titulo": link.get_text(" ", strip=True) or Path(urlparse(target).path).name, "url": target})
    key = "segura-notice-" + hashlib.sha256(page_url.rstrip("/").encode()).hexdigest()[:20]
    return {
        "id": key,
        "fuente": "segura_web_municipal",
        "sede": OFFICIAL_HOST,
        "url": page_url,
        "titulo": title,
        "categoria": "Lan eskaintza orokorra",
        "procedimiento": None,
        "fecha_publicacion": _iso_date(title + " " + text),
        "expediente": None,
        "descripcion": text[:4000] or None,
        "adjuntos": list(attachments.values()),
    }


class SeguraAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the discoverable public employment archive; flag missing coverage."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        if not _official(board_url):
            raise ValueError(f"Segura archive must use HTTPS on {OFFICIAL_HOST}")
        session = requests.Session()
        headers = {"User-Agent": USER_AGENT}
        visited: set[str] = set()
        page_urls: list[str] = []
        notice_links: dict[str, dict] = {}
        current: str | None = board_url
        truncated = True  # known gap: no universal public notice archive found
        index_pages = 0
        while current:
            canonical = current.rstrip("/")
            if canonical in visited:
                truncated = True
                break
            if index_pages >= 100:
                truncated = True
                break
            visited.add(canonical)
            try:
                response = session.get(current, timeout=30, headers=headers)
                response.raise_for_status()
            except requests.RequestException:
                if not page_urls:
                    raise
                truncated = True
                break
            if not _official(response.url):
                raise ValueError(f"Unexpected redirect outside Segura official domain: {response.url}")
            page_urls.append(response.url)
            index_pages += 1
            links, next_page = parse_index(response.text, response.url)
            for row in links:
                notice_links.setdefault(row["url"], row)
            current = next_page
        rows: dict[str, dict] = {}
        for url, stub in notice_links.items():
            try:
                response = session.get(url, timeout=30, headers=headers)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                continue
            if not _official(response.url):
                raise ValueError(f"Unexpected notice redirect outside Segura official domain: {response.url}")
            record = parse_notice(response.text, response.url, stub["titulo"])
            # Keep source dates only when they were explicitly present in source.
            if not record["fecha_publicacion"]:
                record["fecha_publicacion"] = stub["fecha_publicacion"]
            rows[record["id"]] = record
            page_urls.append(response.url)
        self.last_capture = {"pages_visited": page_urls, "rows": len(rows)}
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, len(page_urls) - 1), truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
