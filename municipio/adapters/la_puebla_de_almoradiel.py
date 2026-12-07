"""Lectores oficiales de anuncios de La Puebla de Almoradiel.

La captura une el tablón Gestiona vigente con los archivos editoriales
municipales dedicados a Bandos y Documentos Municipales.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SETTINGS = {
    "slug": "la-puebla-de-almoradiel",
    "name": "La Puebla de Almoradiel",
    "ine": "45135",
    "province": "Toledo",
    "region": "castilla-la-mancha",
    "base_url": "https://lapuebladealmoradiel.es/",
    "board_url": "https://lapuebladealmoradiel.sedelectronica.es/board/",
    "archives": (
        "https://lapuebladealmoradiel.es/categoria/documentos-municipales/",
        "https://lapuebladealmoradiel.es/categoria/documentos/bandos/",
        "https://lapuebladealmoradiel.es/categoria/empleo/",
        "https://lapuebladealmoradiel.es/categoria/documentos/ordenanzas-municipales/",
        "https://lapuebladealmoradiel.es/categoria/perfil-del-contratante/",
    ),
}
USER_AGENT = "homes-municipio-anuncios/1.0 (+public municipal archive capture)"
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_SPANISH_DATE = re.compile(
    r"\b(\d{1,2})\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|"
    r"septiembre|octubre|noviembre|diciembre),?\s+(\d{4})\b", re.I
)
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def _stable_id(url: str) -> str:
    parsed = urlparse(url)
    identity = f"{parsed.netloc.lower()}{parsed.path.rstrip('/')}"
    return "lapuebla-web-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]


def _published_date(article: Any) -> str | None:
    time_tag = article.select_one("time[datetime]")
    date = (time_tag.get("datetime") or "")[:10] if time_tag else ""
    if _DATE.fullmatch(date):
        return date
    # The municipal WordPress theme prints Spanish dates as visible text only.
    visible = article.select_one(".herald-date, .updated, .entry-date")
    match = _SPANISH_DATE.search(visible.get_text(" ", strip=True) if visible else "")
    if not match:
        return None
    day, month, year = int(match.group(1)), _MONTHS[match.group(2).lower()], int(match.group(3))
    try:
        from datetime import date as _date
        return _date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_archive_page(document: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one official WordPress archive page without subject filtering."""
    soup = BeautifulSoup(document, "html.parser")
    records: list[dict[str, Any]] = []
    for article in soup.select("article"):
        heading = article.select_one("h1 a[href], h2 a[href], h3 a[href]")
        if heading is None:
            heading = article.select_one("a[href] .entry-title")
        if heading is None:
            continue
        link = heading.get("href") or (heading.parent.get("href") if heading.parent else None)
        title = _clean(heading.get_text(" ", strip=True))
        if not link or not title:
            continue
        url = urljoin(page_url, link)
        if urlparse(url).hostname != "lapuebladealmoradiel.es":
            continue
        date = _published_date(article)
        excerpt = article.select_one(".entry-content, .entry-excerpt, .herald-post-excerpt, .entry-summary")
        categories = [
            _clean(a.get_text(" ", strip=True))
            for a in article.select(".meta-category a, .entry-category a, .post-categories a, .cat-links a")
            if _clean(a.get_text(" ", strip=True))
        ]
        records.append({
            "id": _stable_id(url), "fuente": "web_municipal", "sede": "lapuebladealmoradiel.es",
            "documento_id": None, "url": url, "titulo": title,
            "fecha_publicacion": date, "categoria": " / ".join(dict.fromkeys(categories)) or None,
            "descripcion": _clean(excerpt.get_text(" ", strip=True)) if excerpt else None,
            "archivo_url": page_url,
        })
    next_link = soup.select_one("nav.herald-pagination a.next[href], a.next.page-numbers[href]")
    return records, urljoin(page_url, next_link["href"]) if next_link else None


def parse_post_page(document: str, post_url: str) -> dict[str, Any]:
    """Read available notice body and public attachment links from a post."""
    soup = BeautifulSoup(document, "html.parser")
    article = soup.select_one("article") or soup
    date = _published_date(article)
    body = article.select_one(".entry-content")
    attachments: list[str] = []
    if body:
        for anchor in body.select("a[href]"):
            href = urljoin(post_url, anchor["href"])
            if urlparse(href).scheme in {"http", "https"} and href not in attachments:
                attachments.append(href)
    return {
        "fecha_publicacion": date,
        "descripcion": _clean(body.get_text(" ", strip=True)) if body else None,
        "adjuntos": attachments,
    }


class LaPueblaDeAlmoradielAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str = SETTINGS["slug"], config: dict[str, Any] | None = None, base_url: str = SETTINGS["base_url"]):
        super().__init__(slug, config, base_url)

    def _planning(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un inventario o feed municipal fiable de planeamiento; la sede publica avisos y expedientes, pero no un registro específico de proyectos."}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._planning(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._planning(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público municipal de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def _get(self, url: str, fetch: Callable[[str], str]) -> str:
        if urlparse(url).hostname != "lapuebladealmoradiel.es":
            raise ValueError(f"URL ajena al sitio municipal: {url}")
        return fetch(url)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union del tablón Gestiona y todos los posts de sus archivos oficiales."""
        if board_url.rstrip("/") != SETTINGS["board_url"].rstrip("/"):
            raise ValueError(f"Tablón municipal no reconocido: {board_url}")
        board = read_board(board_url)
        rows: dict[str, dict[str, Any]] = {row["id"]: row for row in board.anuncios}
        pages_visited = board.clicks + 1
        truncated = board.truncated
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})

        def fetch(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != "lapuebladealmoradiel.es":
                raise ValueError(f"Redirección fuera del dominio municipal: {response.url}")
            return response.text

        seen_archives: set[str] = set()
        seen_posts: set[str] = set()
        for start in SETTINGS["archives"]:
            page_url: str | None = start
            while page_url:
                if page_url in seen_archives:
                    truncated = True
                    break
                seen_archives.add(page_url)
                pages_visited += 1
                try:
                    page = self._get(page_url, fetch)
                    records, next_page = parse_archive_page(page, page_url)
                except Exception:
                    truncated = True
                    break
                for record in records:
                    seen_posts.add(record["url"])
                    rows.setdefault(record["id"], record)
                page_url = next_page

        # Fetch post bodies to retain source descriptions and attachments.
        for post_url in sorted(seen_posts):
            pages_visited += 1
            try:
                detail = parse_post_page(self._get(post_url, fetch), post_url)
            except Exception:
                truncated = True
                continue
            row = rows[_stable_id(post_url)]
            if detail["fecha_publicacion"]:
                row["fecha_publicacion"] = detail["fecha_publicacion"]
            if detail["descripcion"]:
                row["descripcion"] = detail["descripcion"]
            if detail["adjuntos"]:
                row["adjuntos"] = detail["adjuntos"]
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=pages_visited, truncated=truncated)

