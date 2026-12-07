"""Municipal public notice sources for Villanueva de la Reina."""
from __future__ import annotations

import hashlib
import re
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://vreina.smartown.es/gobierno-abierto/documentacion/"
USER_AGENT = "homes-municipio-villanueva-de-la-reina/1.0"


class _ArchiveParser(HTMLParser):
    """Collect each official downloadable document and its visible title."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.href: str | None = None
        self.label: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            self.href = dict(attrs).get("href")
            self.label = []

    def handle_data(self, data: str) -> None:
        if self.href is not None:
            self.label.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self.href is not None:
            href = self.href
            label = " ".join(" ".join(self.label).split())
            if ".pdf" in href.lower():
                self.links.append((href, label))
            self.href = None
            self.label = []


def _read_archive(url: str = ARCHIVE_URL) -> list[dict[str, Any]]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        page_url = response.geturl()
        body = response.read(4_000_000).decode("utf-8", "replace")
    parser = _ArchiveParser()
    parser.feed(body)
    # A missing archive/listing is a source failure, never a successful empty capture.
    if not parser.links:
        raise RuntimeError(f"El archivo oficial no contiene documentos: {page_url}")
    records: dict[str, dict[str, Any]] = {}
    for href, label in parser.links:
        # A few legacy CMS links contain a malformed http://wp-content host.
        if href.lower().startswith("http://wp-content/"):
            href = "https://vreina.smartown.es/" + href[len("http://"):]
        doc_url = urljoin(page_url, href)
        title = re.sub(r"\s+", " ", label).strip()
        if not title or title.lower() == "descargar":
            title = doc_url.rsplit("/", 1)[-1].removesuffix(".pdf")
        # Duplicate visible and “Descargar” links point at the same document.
        key = doc_url.split("#", 1)[0]
        records.setdefault(key, {
            "id": "villanuevadelareina-archivo-" + hashlib.sha256(key.encode()).hexdigest()[:24],
            "fuente": "archivo_municipal_exposicion_publica",
            "fuente_original": "archivo_municipal_exposicion_publica",
            "sede": "vreina.smartown.es",
            "documento_id": None,
            "url": doc_url,
            "titulo": title,
            "adjuntos": [doc_url],
            "categoria": None,
            "expediente": None,
            "procedimiento": None,
            "descripcion": None,
            "fecha_publicacion": None,
        })
    return list(records.values())


class VillanuevaDeLaReinaAdapter(AyuntamientoAdapter):
    """Uses shared Gestiona pagination and unions the municipal public archive."""
    def _empty(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        for item in board.anuncios:
            item["fuente_original"] = "gestiona"
        archive = _read_archive()
        records: dict[str, dict[str, Any]] = {item["id"]: item for item in board.anuncios}
        for item in archive:
            records.setdefault(item["id"], item)
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=board.clicks,
            truncated=board.truncated,
        )
