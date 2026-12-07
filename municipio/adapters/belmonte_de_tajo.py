"""Public municipal notice sources for Belmonte de Tajo."""
from __future__ import annotations

import hashlib
import re
import urllib.request
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://belmontedetajo.sedelectronica.es/board/"
BANDOS_URL = "https://www.belmontedetajo.es/index.php/tu-ayuntamiento/bandos-municipales"
MUNICIPAL_HOSTS = {"www.belmontedetajo.es", "belmontedetajo.es"}
USER_AGENT = "homes-municipio-belmonte-de-tajo/1.0"
_ARTICLE_PATH = re.compile(r"/index\.php/component/content/article/")


class _ArchiveParser(HTMLParser):
    """Capture the linked items displayed by the dedicated municipal archive."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.anchors: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            title = " ".join("".join(self._text).split())
            self.anchors.append((self._href, title))
            self._href = None
            self._text = []


def _fetch(url: str, *, timeout: float = 30) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError(f"respuesta excede 2 MB: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def parse_archive_index(page: str, source_url: str = BANDOS_URL) -> list[dict[str, str]]:
    """Return every article linked by the official Bandos Municipales page."""
    parsed = _ArchiveParser()
    parsed.feed(page)
    rows: dict[str, dict[str, str]] = {}
    for href, title in parsed.anchors:
        url = urljoin(source_url, href)
        host = (urlparse(url).hostname or "").lower()
        if host not in MUNICIPAL_HOSTS or not _ARTICLE_PATH.search(urlparse(url).path):
            continue
        if not title:
            continue
        canonical = url.split("#", 1)[0]
        rows.setdefault(canonical, {"titulo": title, "url": canonical})
    return list(rows.values())


def _archive_detail(url: str) -> dict[str, Any]:
    soup = BeautifulSoup(_fetch(url), "html.parser")
    heading = soup.find("h1")
    content = heading.find_parent(class_="article-details") if heading else None
    if content is None:
        raise ValueError(f"no se encontró el contenido del anuncio: {url}")
    published = None
    time_tag = content.find("time", attrs={"datetime": True})
    if time_tag:
        try:
            from datetime import datetime
            published = datetime.fromisoformat(time_tag["datetime"]).date().isoformat()
        except (TypeError, ValueError):
            pass
    description = " ".join(
        value for value in (p.get_text(" ", strip=True) for p in content.select("p")) if value
    )
    attachments = []
    file_suffixes = (".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".ods")
    for anchor in content.select("a[href]"):
        absolute = urljoin(url, anchor["href"])
        if urlparse(absolute).path.lower().endswith(file_suffixes):
            attachments.append({"titulo": anchor.get_text(" ", strip=True), "url": absolute})
    return {
        "descripcion": description or None,
        "fecha_publicacion": published,
        "adjuntos": attachments,
    }


def _publication_key(row: dict[str, Any]) -> tuple[str, str | None]:
    title = unicodedata.normalize("NFKD", str(row.get("titulo") or "").casefold())
    title = "".join(char for char in title if not unicodedata.combining(char))
    title = " ".join(title.split())
    return title, row.get("fecha_publicacion")


class BelmonteDeTajoAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the shared Gestiona board plus the official bandos archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.belmontedetajo.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The Gestiona endpoint is read with the project-wide shared pagination
        # reader. The municipal archive is a second official publication list.
        board = read_board(board_url)
        truncated = board.truncated
        archive_items: list[dict[str, str]] = []
        clicks = board.clicks
        try:
            archive_items = parse_archive_index(_fetch(BANDOS_URL))
            clicks += 1
        except Exception:  # noqa: BLE001 - preserve board capture and surface gap
            return BoardResult(board_url=board_url, anuncios=board.anuncios,
                               clicks=clicks, truncated=True)

        by_id = {row["id"]: row for row in board.anuncios}
        publications = {_publication_key(row): row for row in by_id.values()}
        for item in archive_items:
            row: dict[str, Any] = {
                "id": "belmonte-bando-" + hashlib.sha256(item["url"].encode()).hexdigest()[:20],
                "fuente": "archivo_bandos_municipales",
                "sede": "www.belmontedetajo.es",
                "url": item["url"],
                "url_listado": BANDOS_URL,
                "titulo": item["titulo"],
                "categoria": "Bandos e Informas Año 2024",
                "procedimiento": None,
                "expediente": None,
                "fecha_publicacion": None,
                "fecha_fin": None,
                "descripcion": None,
                "adjuntos": [],
            }
            try:
                row.update(_archive_detail(item["url"]))
                clicks += 1
            except Exception:  # noqa: BLE001 - retain indexed record, mark partial
                truncated = True
            key = _publication_key(row)
            existing = publications.get(key) if key[0] and key[1] else None
            if existing is not None:
                mirrors = existing.setdefault("fuentes_adicionales", [])
                mirrors.append({"url": row["url"], "url_listado": BANDOS_URL,
                                "categoria": row["categoria"],
                                "descripcion": row.get("descripcion"),
                                "adjuntos": row.get("adjuntos", [])})
                continue
            by_id.setdefault(row["id"], row)
            if key[0] and key[1]:
                publications[key] = row
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()),
                           clicks=clicks, truncated=truncated)

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
