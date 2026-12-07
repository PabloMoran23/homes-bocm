"""Beas de Granada notice sources: Gestiona board and municipal archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://beasdegranada.es/participacion/anuncios/"
MUNICIPAL_HOST = "beasdegranada.es"
DEFAULT_USER_AGENT = "homes-municipio-beas-de-granada/1.0"
MAX_ARCHIVE_PAGES = 100
MAX_ARCHIVE_RECORDS = 1000


def _iso_spanish_date(value: str) -> str | None:
    """Convert explicit Spanish long dates or numeric dates to ISO."""
    months = {
        "enero": 1, "febrero": 2, "marzo": 3, "abril": 4,
        "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
        "septiembre": 9, "setiembre": 9, "octubre": 10,
        "noviembre": 11, "diciembre": 12,
    }
    value = " ".join(value.lower().split())
    match = re.search(r"\b(\d{1,2})\s+de\s+([a-záéíóú]+)\s+(?:de\s+)?(\d{4})\b", value)
    if match and match.group(2) in months:
        day, month, year = int(match.group(1)), months[match.group(2)], int(match.group(3))
    else:
        match = re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b", value)
        if not match:
            return None
        day, month, year = map(int, match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _absolute_local_url(url: str, base: str) -> str | None:
    target = urljoin(base, url)
    parsed = urlparse(target)
    if parsed.scheme not in {"http", "https"} or parsed.hostname != MUNICIPAL_HOST:
        return None
    return target


def parse_archive_page(page_html: str, page_url: str) -> tuple[list[str], list[str]]:
    """Return official article URLs and exposed next/archive page URLs."""
    soup = BeautifulSoup(page_html, "html.parser")
    container = soup.select_one(".resultados_listado")
    if container is None:
        raise ValueError(f"Municipal archive markup missing at {page_url}")
    article_urls: list[str] = []
    for anchor in container.select('a[href*="/participacion/anuncios/"]'):
        target = _absolute_local_url(anchor["href"], page_url)
        if target and target.rstrip("/") != ARCHIVE_URL.rstrip("/"):
            article_urls.append(target)

    next_urls: list[str] = []
    for anchor in soup.select("a[href]"):
        href = anchor.get("href", "")
        label = " ".join(anchor.get_text(" ", strip=True).lower().split())
        rel = " ".join(anchor.get("rel", [])).lower()
        if rel == "next" or label in {"siguiente", "»", "›", "next"}:
            target = _absolute_local_url(href, page_url)
            if target and target != page_url:
                next_urls.append(target)
    for anchor in soup.select(
        ".pagination a[href], .paginacion a[href], .paginador a[href], .navegacion_paginacion a[href]"
    ):
        target = _absolute_local_url(anchor.get("href", ""), page_url)
        if target and target != page_url:
            next_urls.append(target)
    return list(dict.fromkeys(article_urls)), list(dict.fromkeys(next_urls))


def parse_archive_article(page_html: str, page_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page_html, "html.parser")
    title_node = soup.select_one(".tituloCabecera") or soup.select_one("main h1, article h1, .contenido h1, h1")
    if title_node is None:
        raise ValueError(f"Municipal notice title missing at {page_url}")
    title = title_node.get_text(" ", strip=True)
    if not title:
        raise ValueError(f"Municipal notice title empty at {page_url}")

    main = soup.select_one(".formatter.noticia") or soup.select_one("main, article, .contenido") or title_node.parent
    text = main.get_text(" ", strip=True)
    publication_date = None
    for node in main.select("time, .fecha, .fecha_publicacion"):
        publication_date = _iso_spanish_date(node.get("datetime") or node.get_text(" ", strip=True))
        if publication_date:
            break
    if not publication_date:
        publication_date = _iso_spanish_date(text)

    attachments: list[dict[str, str]] = []
    for anchor in main.select("a[href]"):
        label = anchor.get_text(" ", strip=True)
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        if label and parsed.scheme in {"http", "https"} and (
            ".pdf" in parsed.path.lower() or "/pdflink/" in parsed.path.lower()
        ):
            attachments.append({"titulo": label, "url": url})

    description = re.sub(r"\s+", " ", text.replace(title, "", 1)).strip()
    for anchor in main.select("a[href]"):
        description = description.replace(anchor.get_text(" ", strip=True), " ")
    if publication_date:
        description = re.sub(r"\b(?:lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo)?\s*\d{1,2}\s+de\s+[a-záéíóú]+\s+(?:de\s+)?\d{4}\b", " ", description, flags=re.I)
    description = re.sub(r"\s+", " ", description).strip(" -|·")
    canonical = page_url.split("#", 1)[0]
    stable_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:20]
    record: dict[str, Any] = {
        "id": f"beas-archive-{stable_id}",
        "fuente": "archivo_municipal",
        "origen_fuente": "archivo_municipal",
        "url": canonical,
        "titulo": title,
        "fecha_publicacion": publication_date,
        "adjuntos": attachments,
    }
    if description:
        record["descripcion"] = description
    return record


class BeasDeGranadaAdapter(AyuntamientoAdapter):
    """Capture the official board plus older notices exposed by the town site."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://beasdegranada.es")

    def _get(self, url: str) -> str:
        response = requests.get(
            url,
            timeout=30,
            headers={"User-Agent": self.config.get("user_agent", DEFAULT_USER_AGENT)},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname != MUNICIPAL_HOST:
            raise ValueError(f"Unexpected municipal archive redirect: {response.url}")
        return response.text

    def _read_archive(self) -> tuple[list[dict[str, Any]], int, bool]:
        pending = [ARCHIVE_URL]
        seen_pages: set[str] = set()
        article_urls: list[str] = []
        truncated = False
        while pending:
            if len(seen_pages) >= MAX_ARCHIVE_PAGES:
                truncated = True
                break
            page_url = pending.pop(0)
            if page_url in seen_pages:
                truncated = True
                continue
            seen_pages.add(page_url)
            try:
                page_html = self._get(page_url)
                articles, next_pages = parse_archive_page(page_html, page_url)
            except Exception:
                truncated = True
                continue
            article_urls.extend(articles)
            for next_page in next_pages:
                if next_page in seen_pages or next_page in pending:
                    truncated = True
                else:
                    pending.append(next_page)

        unique_articles = list(dict.fromkeys(article_urls))
        if len(unique_articles) > MAX_ARCHIVE_RECORDS:
            unique_articles = unique_articles[:MAX_ARCHIVE_RECORDS]
            truncated = True
        records: list[dict[str, Any]] = []
        for article_url in unique_articles:
            try:
                records.append(parse_archive_article(self._get(article_url), article_url))
            except Exception:
                truncated = True
        return records, max(0, len(seen_pages) - 1), truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        current = read_board(board_url)
        archive, archive_extra_pages, archive_truncated = self._read_archive()
        by_id: dict[str, dict[str, Any]] = {item["id"]: item for item in current.anuncios}
        # If both official views expose the same dated title, retain the board
        # record, which includes the original category and procedure fields.
        signatures = {
            (" ".join(str(x.get("titulo", "")).casefold().split()), x.get("fecha_publicacion"))
            for x in by_id.values()
        }
        for item in archive:
            signature = (" ".join(item["titulo"].casefold().split()), item.get("fecha_publicacion"))
            if signature in signatures:
                continue
            by_id.setdefault(item["id"], item)
            signatures.add(signature)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=current.clicks + archive_extra_pages,
            truncated=current.truncated or archive_truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
