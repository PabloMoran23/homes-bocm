"""Adapter shell for Los Guájares; announcements use the shared Gestiona reader."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://www.losguajares.es/participacion/anuncios/"
ARCHIVE_HOST = "www.losguajares.es"
_DATE = re.compile(r"\b(jueves|miércoles|martes|lunes|domingo|sábado|viernes)?\s*(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+(\d{4})\b", re.I)
_MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
           "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}


def _iso_date(text: str) -> str | None:
    match = _DATE.search(text)
    if not match:
        return None
    day, month, year = int(match.group(2)), _MONTHS[match.group(3).lower()], int(match.group(4))
    return f"{year:04d}-{month:02d}-{day:02d}"


def parse_archive_index(page: str, page_url: str = ARCHIVE_URL) -> list[str]:
    soup = BeautifulSoup(page, "html.parser")
    urls = []
    for anchor in soup.select('a[href]'):
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.hostname == ARCHIVE_HOST and parsed.path.startswith("/participacion/anuncios/") and parsed.path.rstrip("/") != "/participacion/anuncios":
            if url not in urls:
                urls.append(url)
    return urls


def parse_archive_notice(page: str, url: str) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    heading = soup.select_one("h1.tituloCabecera") or soup.find(["h1", "h2"])
    if heading is None or not heading.get_text(" ", strip=True):
        raise ValueError(f"No notice title in {url}")
    title = heading.get_text(" ", strip=True)
    text = soup.get_text(" ", strip=True)
    attachments = []
    board_links = []
    for anchor in soup.select("a[href]"):
        target = urljoin(url, anchor["href"])
        if urlparse(target).hostname == ARCHIVE_HOST and (".pdf" in urlparse(target).path.lower() or "/pdflink/" in urlparse(target).path.lower()):
            attachments.append(target)
        elif (urlparse(target).hostname == "losguajares.sedelectronica.es" and "/board" in urlparse(target).path
              and anchor.get_text(" ", strip=True).lower().rstrip(".") == "ver anuncio"):
            board_links.append(target)
    return {
        "id": "los-guajares-web-" + hashlib.sha256(url.encode()).hexdigest()[:20],
        "fuente": "web_municipal_anuncios",
        "sede": ARCHIVE_HOST,
        "url": url,
        "titulo": title,
        "categoria": "Anuncios",
        "fecha_publicacion": _iso_date(text),
        "adjuntos": attachments,
        "enlaces_anuncio": board_links,
    }


def read_site_archive(*, get=requests.get) -> tuple[list[dict], int, bool]:
    """Fetch every linked municipal Anuncios detail page and retain gaps."""
    visited = 0
    truncated = False
    try:
        response = get(ARCHIVE_URL, timeout=30, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != ARCHIVE_HOST:
            raise ValueError("unexpected archive redirect")
        visited += 1
        detail_urls = parse_archive_index(response.text, response.url)
    except Exception:
        return [], visited, True
    rows = []
    for url in detail_urls:
        try:
            response = get(url, timeout=30, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
            response.raise_for_status()
            if urlparse(response.url).hostname != ARCHIVE_HOST:
                raise ValueError("unexpected detail redirect")
            visited += 1
            rows.append(parse_archive_notice(response.text, response.url))
        except Exception:
            truncated = True
    return rows, visited, truncated


def _dedupe_key(row: dict) -> tuple:
    title = unicodedata.normalize("NFKD", str(row.get("titulo") or "")).casefold()
    title = "".join(char for char in title if not unicodedata.combining(char))
    title = re.sub(r"\W+", " ", title).strip()
    return title, row.get("fecha_publicacion") or ""


class LosGuajaresAdapter(AyuntamientoAdapter):
    """The official municipal board is managed by Gestiona."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        archive_rows, pages, archive_truncated = read_site_archive()
        by_id = {}
        seen_notices = set()
        for row in [*board.anuncios, *archive_rows]:
            key = row.get("id") or _dedupe_key(row)
            if key in by_id or _dedupe_key(row) in seen_notices:
                continue
            by_id[key] = row
            seen_notices.add(_dedupe_key(row))
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=board.clicks + pages,
            truncated=board.truncated or archive_truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No reliable municipal planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
