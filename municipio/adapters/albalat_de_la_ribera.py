"""Configuración de fuentes municipales de Albalat de la Ribera."""
from __future__ import annotations

import hashlib
import re
import urllib.request
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

WEBSITE_HOME = "https://www.albalatdelaribera.es/va"
USER_AGENT = "homes-municipio-albalat-de-la-ribera/1.0"


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.paragraphs: list[str] = []
        self._href: str | None = None
        self._anchor: list[str] = []
        self._paragraph: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "a":
            self._href = attrs_dict.get("href")
            self._anchor = []
        elif tag == "p":
            self._paragraph = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._anchor.append(data)
        if self._paragraph is not None:
            self._paragraph.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            title = " ".join(" ".join(self._anchor).split())
            if title:
                self.links.append((self._href, title))
            self._href = None
            self._anchor = []
        elif tag == "p" and self._paragraph is not None:
            text = " ".join(" ".join(self._paragraph).split())
            if text:
                self.paragraphs.append(text)
            self._paragraph = None


def _get(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError(f"Respuesta demasiado grande: {url}")
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")


def _site_notices() -> BoardResult:
    """Read the municipality website's exposed Avisos carousel and detail pages."""
    home_html = _get(WEBSITE_HOME)
    home = _Page()
    home.feed(home_html)
    links: dict[str, str] = {}
    for href, title in home.links:
        if re.search(r"/va/(?:noticia-)?aviso-pagina/", href):
            links.setdefault(urljoin(WEBSITE_HOME, unescape(href)), title)

    rows: list[dict[str, Any]] = []
    truncated = False
    for url, title in links.items():
        try:
            detail = _Page()
            detail.feed(_get(url))
        except Exception:
            truncated = True
            continue
        attachments = [
            urljoin(url, unescape(href))
            for href, _ in detail.links
            if re.search(r"\.(?:pdf|docx?|odt|xlsx?)(?:$|[?#])", href, re.I)
        ]
        content = "\n".join(detail.paragraphs)
        row: dict[str, Any] = {
            "id": "albalat-web-aviso-" + hashlib.sha256(url.encode()).hexdigest()[:20],
            "fuente": "web_municipal_avisos",
            "sede": "www.albalatdelaribera.es",
            "titulo": title,
            "url": url,
            "categoria": "Avisos",
        }
        if content:
            row["descripcion"] = content
        if attachments:
            row["adjuntos"] = attachments
        rows.append(row)
    return BoardResult(board_url=WEBSITE_HOME, anuncios=rows, clicks=0, truncated=truncated)


class AlbalatDeLaRiberaAdapter(AyuntamientoAdapter):
    """El tablón de anuncios usa el lector común de sedes Gestiona."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://albalatdelaribera.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
        except Exception:
            board = BoardResult(board_url=board_url, anuncios=[], clicks=0, truncated=True)
        try:
            website = _site_notices()
        except Exception:
            website = BoardResult(board_url=WEBSITE_HOME, anuncios=[], clicks=0, truncated=True)
        merged: dict[str, dict[str, Any]] = {}
        for row in [*board.anuncios, *website.anuncios]:
            merged.setdefault(str(row["id"]), row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(merged.values()),
            clicks=board.clicks + website.clicks,
            truncated=board.truncated or website.truncated,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un inventario municipal fiable de proyectos"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
