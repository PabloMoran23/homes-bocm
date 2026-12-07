"""Public municipal notice capture for Val de San Vicente.

Reads the public Gestiona board through the shared reader and the municipality's
separate Joomla "Bandos y Anuncios" archive. No topic filtering is applied.
"""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://www.aytovaldesanvicente.es/index.php/nuestro-municipio-2/bandos-y-anuncios"
MUNICIPAL_HOST = "www.aytovaldesanvicente.es"
USER_AGENT = "homes-municipio-val-de-san-vicente/1.0"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
DATE_RE = re.compile(r"\b(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s+(?:de\s+)?(\d{4})\b", re.I)


def _iso_date(text: str) -> str | None:
    match = DATE_RE.search(text or "")
    if not match:
        return None
    day, month, year = match.groups()
    number = MONTHS.get(month.lower())
    if not number:
        return None
    try:
        return date(int(year), number, int(day)).isoformat()
    except ValueError:
        return None


def _stable_id(source: str, url: str) -> str:
    return f"valdesanvicente-{source}-{hashlib.sha256(url.encode('utf-8')).hexdigest()[:24]}"


def parse_archive_page(page: str, page_url: str = ARCHIVE_URL) -> tuple[list[dict], list[str]]:
    """Return every linked notice in the official archive page and next pages."""
    soup = BeautifulSoup(page, "html.parser")
    base_path = urlparse(ARCHIVE_URL).path.rstrip("/") + "/"
    rows: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        path = parsed.path
        if parsed.hostname != MUNICIPAL_HOST or not path.startswith(base_path):
            continue
        suffix = path[len(base_path):].strip("/")
        if not suffix or "/" in suffix:
            continue
        title = anchor.get_text(" ", strip=True)
        if not title or title.lower() in {"siguiente", "next", "anterior", "previous"}:
            continue
        canonical = urlunparse((parsed.scheme, parsed.netloc, parsed.path, "", "", ""))
        rows.setdefault(canonical, {
            "id": _stable_id("web", canonical),
            "fuente": "web_municipal_bandos_anuncios",
            "url": canonical,
            "titulo": title,
            "categoria": "Bandos y anuncios",
            "listado_url": ARCHIVE_URL,
        })

    next_pages: list[str] = []
    for anchor in soup.select("a[href]"):
        label = anchor.get_text(" ", strip=True).lower()
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        query = parse_qs(parsed.query)
        is_next = label in {"siguiente", "next", "›", "»", "siguiente »"} or anchor.get("rel") == ["next"]
        is_offset = any(k in query for k in ("limitstart", "start"))
        if is_next or is_offset:
            if parsed.hostname == MUNICIPAL_HOST and parsed.path.rstrip("/") == urlparse(ARCHIVE_URL).path.rstrip("/"):
                next_pages.append(href)
    return list(rows.values()), list(dict.fromkeys(next_pages))


def parse_notice_detail(page: str, record: dict) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    result = dict(record)
    article = soup.select_one(".com-content-article__body, .item-page, article") or soup
    title = soup.select_one("h1")
    if title and title.get_text(" ", strip=True):
        result["titulo"] = title.get_text(" ", strip=True)
    body_text = article.get_text(" ", strip=True)
    result["descripcion"] = body_text or None
    time_tag = soup.select_one("time[datetime]")
    date_value = None
    if time_tag:
        value = (time_tag.get("datetime") or "")[:10]
        try:
            date_value = date.fromisoformat(value).isoformat()
        except ValueError:
            pass
    if date_value is None:
        date_value = _iso_date(body_text)
    result["fecha_publicacion"] = date_value
    attachments = []
    for anchor in article.select("a[href]"):
        target = urljoin(record["url"], anchor["href"])
        parsed = urlparse(target)
        if parsed.scheme in {"http", "https"} and parsed.hostname == MUNICIPAL_HOST and (
            "/_Descargas/" in parsed.path or "/documents/" in parsed.path
        ):
            attachments.append({"titulo": anchor.get_text(" ", strip=True) or None, "url": target})
    result["adjuntos"] = list({item["url"]: item for item in attachments}.values())
    return result


class ValDeSanVicenteAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter used by the shared anuncios runner; projects are not verified."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url, user_agent=USER_AGENT)
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        records: dict[str, dict] = {row["id"]: row for row in board.anuncios}
        for row in records.values():
            row.setdefault("fuente_original", "gestiona")
        pending = [ARCHIVE_URL]
        visited: set[str] = set()
        clicks = board.clicks
        truncated = board.truncated
        max_pages = 100
        while pending and len(visited) < max_pages:
            page_url = pending.pop(0)
            parsed_page = urlparse(page_url)
            normalized = urlunparse((parsed_page.scheme, parsed_page.netloc, parsed_page.path,
                                     parsed_page.params, parsed_page.query, ""))
            if normalized in visited:
                truncated = True
                continue
            visited.add(normalized)
            try:
                response = session.get(page_url, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != MUNICIPAL_HOST:
                    raise ValueError("unexpected redirect from municipal archive")
                parsed_rows, next_pages = parse_archive_page(response.text, response.url)
            except (requests.RequestException, ValueError):
                truncated = True
                break
            clicks += 1
            for record in parsed_rows:
                try:
                    detail = session.get(record["url"], timeout=30)
                    detail.raise_for_status()
                    if urlparse(detail.url).hostname != MUNICIPAL_HOST:
                        raise ValueError("unexpected notice redirect")
                    row = parse_notice_detail(detail.text, record)
                    clicks += 1
                except (requests.RequestException, ValueError):
                    row = record
                    truncated = True
                row["fuente_original"] = "web_municipal_bandos_anuncios"
                records.setdefault(row["id"], row)
            pending.extend(url for url in next_pages if url not in visited)
        if pending or len(visited) >= max_pages:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "reason": "No se verificó un feed municipal fiable de proyectos de planeamiento."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
