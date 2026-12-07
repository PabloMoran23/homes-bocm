"""Adapter municipal de Cebolla (Toledo).

La captura de anuncios la hace el lector compartido Gestiona mediante el
board_url configurado en el manifest. No se ha verificado un inventario de
planeamiento municipal fiable.
"""
from __future__ import annotations

import json
import hashlib
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://www.ayuntamientodecebolla.com/actualidad/anuncios/"
USER_AGENT = "homes-municipio-anuncios/1.0"
MONTHS = {"enero": "01", "febrero": "02", "marzo": "03", "abril": "04", "mayo": "05", "junio": "06", "julio": "07", "agosto": "08", "septiembre": "09", "octubre": "10", "noviembre": "11", "diciembre": "12"}


def _date(text: str) -> str | None:
    match = re.search(r"\b(\d{1,2})\s+(?:de\s+)?([a-záéíóú]+)\s+(?:de\s+)?(\d{4})\b", text, re.I)
    if not match:
        return None
    month = MONTHS.get(match.group(2).lower())
    return f"{match.group(3)}-{month}-{int(match.group(1)):02d}" if month else None


def _archive_page(html: str, page_url: str) -> tuple[list[dict], list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for article in soup.select("article"):
        link = article.select_one("h2 a[href], h3 a[href]")
        if not link:
            continue
        url = urljoin(page_url, link["href"])
        if urlparse(url).hostname != "www.ayuntamientodecebolla.com":
            continue
        title = link.get_text(" ", strip=True)
        date_node = article.select_one("time, .fecha, .date, .entry-date")
        date_text = (date_node.get("datetime", "") + " " + date_node.get_text(" ", strip=True)) if date_node else ""
        description = article.get_text(" ", strip=True)
        category = article.select_one(".cat-name")
        rows.append({"url": url, "titulo": title, "fecha_publicacion": _date(date_text), "descripcion": description,
                     "categoria": category.get_text(" ", strip=True) if category else None})
    pages = []
    for link in soup.select("a[href]"):
        target = urljoin(page_url, link["href"])
        path = urlparse(target).path
        if urlparse(target).hostname == "www.ayuntamientodecebolla.com" and re.fullmatch(r"/actualidad/anuncios/page/\d+/?", path):
            pages.append(target)
    return rows, pages


def _detail_attachments(html: str, url: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    result = []
    seen = set()
    for link in soup.select("a[href]"):
        target = urljoin(url, link["href"])
        if urlparse(target).hostname != "www.ayuntamientodecebolla.com":
            continue
        if re.search(r"\.(?:pdf|docx?|xlsx?|odt|zip)(?:$|\?)", urlparse(target).path, re.I) and target not in seen:
            seen.add(target)
            result.append({"titulo": link.get_text(" ", strip=True), "url": target})
    return result


class CebollaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter sin feed de licencias ni proyectos verificado."""

    @staticmethod
    def _write(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Une el tablón Gestiona con el archivo oficial municipal de anuncios."""
        board = read_board(board_url, delay_s=0)
        for row in board.anuncios:
            row["fuente_original"] = "gestiona"
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        pending = [ARCHIVE_URL]
        seen_pages: set[str] = set()
        archive: dict[str, dict] = {}
        truncated = board.truncated
        while pending:
            page_url = pending.pop(0)
            if page_url in seen_pages:
                continue
            seen_pages.add(page_url)
            try:
                response = session.get(page_url, timeout=30)
                response.raise_for_status()
                rows, next_pages = _archive_page(response.text, page_url)
            except (requests.RequestException, ValueError):
                truncated = True
                continue
            for url in next_pages:
                if url not in seen_pages and url not in pending:
                    pending.append(url)
            for row in rows:
                archive.setdefault(row["url"], row)
        # Read each official notice page for documents and complete description.
        for row in archive.values():
            try:
                response = session.get(row["url"], timeout=30)
                response.raise_for_status()
                soup = BeautifulSoup(response.text, "html.parser")
                content = soup.select_one(".entry-content, .post-content, article")
                if content:
                    row["descripcion"] = content.get_text(" ", strip=True)
                    row["adjuntos"] = _detail_attachments(str(content), row["url"])
                else:
                    row["adjuntos"] = []
            except (requests.RequestException, ValueError):
                row["adjuntos"] = []
                truncated = True
            row["id"] = "cebolla-web-" + hashlib.sha256(row["url"].encode()).hexdigest()[:24]
            row["fuente_original"] = "web_municipal"
        # Merge exact title/date duplicates while retaining documents from both sources.
        by_key = {(str(r.get("titulo", "")).casefold().strip(), r.get("fecha_publicacion")): r for r in board.anuncios}
        for row in archive.values():
            key = (str(row.get("titulo", "")).casefold().strip(), row.get("fecha_publicacion"))
            if key in by_key:
                by_key[key].setdefault("fuentes_adicionales", []).append({"fuente": "web_municipal", "url": row["url"], "adjuntos": row.get("adjuntos", [])})
            else:
                by_key[key] = row
        detail_pages = len(archive)
        return BoardResult(board_url=board_url, anuncios=list(by_key.values()),
                           clicks=board.clicks + max(0, len(seen_pages) - 1) + detail_pages,
                           truncated=truncated)
