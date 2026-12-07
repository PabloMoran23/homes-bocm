"""Official notice capture for Torrenueva (Ciudad Real).

The reader unions the active Gestiona board with the municipality's paginated
"Publicaciones Municipales" archive. The latter is a dedicated municipal mirror
and exposes old publications no longer visible on the active board.
"""
from __future__ import annotations

import hashlib
import re
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://www.ayuntamientotorrenueva.es/ayuntamiento/administracion-y-gestion/publicaciones-municipales"
WEB_HOST = "www.ayuntamientotorrenueva.es"
USER_AGENT = "homes-municipio-torrenueva/1.0"
MAX_ARCHIVE_PAGES = 100


def _iso_date(value: str) -> str | None:
    value = " ".join(value.split())
    for fmt in ("%d %B %Y", "%d %b %Y", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _date_in(text: str) -> str | None:
    months = {"enero":"January", "febrero":"February", "marzo":"March", "abril":"April", "mayo":"May", "junio":"June", "julio":"July", "agosto":"August", "septiembre":"September", "setiembre":"September", "octubre":"October", "noviembre":"November", "diciembre":"December"}
    translated = text.lower()
    for es, en in months.items():
        translated = re.sub(rf"\b{es}\b", en, translated)
    match = re.search(r"\b\d{1,2}\s+[A-Za-zÁÉÍÓÚáéíóú]+\s+\d{4}\b|\b\d{1,2}[/-]\d{1,2}[/-]\d{4}\b", translated)
    return _iso_date(match.group(0)) if match else None


def _canonical(url: str) -> str:
    parsed = urlparse(url)
    return urlunparse((parsed.scheme, parsed.netloc.lower(), parsed.path.rstrip("/"), "", "", ""))


def parse_archive_page(page: str, page_url: str = ARCHIVE_URL) -> tuple[list[dict], str | None]:
    """Parse all notice article cards and the next archive page link."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict] = {}
    for anchor in soup.select(f'a[href*="/publicaciones-municipales/"]'):
        href = anchor.get("href", "")
        target = urljoin(page_url, href)
        parsed = urlparse(target)
        if parsed.hostname != WEB_HOST or parsed.path.rstrip("/") == urlparse(ARCHIVE_URL).path:
            continue
        title = " ".join(anchor.get_text(" ", strip=True).split())
        if not title or title.lower() in {"leer más", "leer más…", "detalles"}:
            continue
        container = anchor.find_parent(["article", "li"]) or anchor.find_parent(class_=re.compile(r"item|article|blog", re.I)) or anchor.parent
        text = " ".join(container.get_text(" ", strip=True).split()) if container else title
        attachments = []
        if container:
            for link in container.select("a[href]"):
                file_url = urljoin(page_url, link["href"])
                if urlparse(file_url).hostname == WEB_HOST and re.search(r"\.(pdf|docx?|xlsx?|odt|zip)(?:$|\?)", urlparse(file_url).path, re.I):
                    attachments.append({"titulo": " ".join(link.get_text(" ", strip=True).split()), "url": file_url})
        date = _date_in(text)
        ident = "torrenueva-web-" + hashlib.sha256(_canonical(target).encode()).hexdigest()[:20]
        rows[ident] = {
            "id": ident, "fuente": "web_municipal", "sede": WEB_HOST,
            "documento_id": _canonical(target).rsplit("/", 1)[-1], "url": _canonical(target),
            "titulo": title, "fecha_publicacion": date,
            "descripcion": text.replace(title, "", 1).strip() or None,
            "categoria": "Publicaciones Municipales", "adjuntos": attachments,
        }
    next_url = None
    for a in soup.select("a[href]"):
        label = " ".join(a.get_text(" ", strip=True).split()).lower()
        if label in {"siguiente", "next", "›", "»"}:
            candidate = urljoin(page_url, a["href"])
            if urlparse(candidate).hostname == WEB_HOST and urlparse(candidate).path.rstrip("/") == urlparse(ARCHIVE_URL).path:
                next_url = candidate
                break
    return list(rows.values()), next_url


def enrich_archive_notice(row: dict, page: str, page_url: str | None = None) -> dict:
    """Use the official publication detail page for full text and attachments."""
    soup = BeautifulSoup(page, "html.parser")
    article = soup.select_one(".item-page") or soup.select_one("article")
    if not article:
        raise ValueError(f"No publication detail content at {page_url or row.get('url')}")
    title_node = article.select_one(".article-title, h1")
    if title_node:
        row["titulo"] = " ".join(title_node.get_text(" ", strip=True).split())
    date_node = article.select_one(".article-info .published, .published")
    if date_node:
        row["fecha_publicacion"] = _date_in(date_node.get_text(" ", strip=True))
    category_node = article.select_one(".category-name")
    if category_node:
        row["categoria"] = " ".join(category_node.get_text(" ", strip=True).split())
    content = article.select_one(".article-content") or article
    row["descripcion"] = " ".join(content.get_text(" ", strip=True).split()) or row.get("descripcion")
    attachments = []
    for link in content.select("a[href]"):
        target = urljoin(page_url or row["url"], link["href"])
        if urlparse(target).hostname == WEB_HOST and re.search(r"\.(pdf|docx?|xlsx?|odt|zip)(?:$|\?)", urlparse(target).path, re.I):
            attachments.append({"titulo": " ".join(link.get_text(" ", strip=True).split()), "url": target})
    if attachments:
        row["adjuntos"] = attachments
    return row


def _dedupe_key(row: dict) -> tuple:
    """Join exact shared documents across the sede and its municipal mirror."""
    title = unicodedata.normalize("NFKC", str(row.get("titulo", ""))).casefold().strip()
    return (title, row.get("fecha_publicacion"))


def read_archive(
    archive_url: str = ARCHIVE_URL,
    *, fetch: Callable[[str], str] | None = None,
    max_pages: int = MAX_ARCHIVE_PAGES,
    delay_s: float = 0.15,
) -> BoardResult:
    """Walk every linked public archive page; failures preserve partial rows."""
    if fetch is None:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        def fetch(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != WEB_HOST:
                raise ValueError(f"Unexpected archive redirect: {response.url}")
            return response.text
    rows: dict[str, dict] = {}
    visited: set[str] = set()
    current: str | None = archive_url
    truncated = False
    clicks = 0
    while current and clicks < max_pages:
        canonical = current
        if canonical in visited:
            truncated = True
            break
        visited.add(canonical)
        try:
            html = fetch(current)
        except Exception:
            truncated = True
            break
        page_rows, next_url = parse_archive_page(html, current)
        for row in page_rows:
            try:
                time.sleep(delay_s)
                detail_html = fetch(row["url"])
                row = enrich_archive_notice(row, detail_html, row["url"])
            except Exception:
                truncated = True
            rows.setdefault(row["id"], row)
        if not page_rows and not next_url:
            # The archive has a landing/listing page; an empty first response is
            # not evidence that the official archive is genuinely empty.
            if clicks == 0:
                truncated = True
            break
        clicks += 1
        current = next_url
        if current:
            time.sleep(delay_s)
    if current and clicks >= max_pages:
        truncated = True
    return BoardResult(board_url=archive_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)


class TorrenuevaAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture current Gestiona notices and the complete municipal archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        archive = read_archive()
        union: dict[tuple, dict] = {}
        for row in [*board.anuncios, *archive.anuncios]:
            key = _dedupe_key(row)
            if key not in union:
                union[key] = row
            else:
                existing = union[key]
                existing["fuentes_urls"] = sorted(set(existing.get("fuentes_urls", [existing.get("url")]) + [row.get("url")]))
                if not existing.get("adjuntos") and row.get("adjuntos"):
                    existing["adjuntos"] = row["adjuntos"]
        return BoardResult(
            board_url=board_url, anuncios=list(union.values()),
            clicks=board.clicks + archive.clicks,
            truncated=board.truncated or archive.truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path):
        return self._write_empty(out_jsonl, "No verified municipal planning register/feed; the Urbanismo page is a collection of project news, not an authoritative planning inventory.")

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        return self._write_empty(out_jsonl, "No reliable public licence register verified.")

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write_empty(path: Path, reason: str):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "reason": reason}
