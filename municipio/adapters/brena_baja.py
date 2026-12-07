"""Adapter for Breña Baja's Gestiona notice board and published planning documents."""
from __future__ import annotations

import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board
from municipio.http import fetch_text
import urllib.request

BOARD_URL = "https://bbaja.sedelectronica.es/board/"
PLANNING_URL = "https://bbaja.es/esp/index.php/ayuntamiento/pgou"


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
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
            self.links.append((self._href, " ".join(" ".join(self._text).split())))
            self._href = None


def parse_planning(html: str, page_url: str = PLANNING_URL) -> list[dict[str, str]]:
    """Extract the official PGO documents without inferring dates or geometry."""
    parser = _Links()
    parser.feed(html)
    host = urlparse(page_url).hostname
    records: dict[str, dict[str, str]] = {}
    for href, title in parser.links:
        target = urljoin(page_url, href)
        parsed = urlparse(target)
        if not title or parsed.scheme not in {"http", "https"}:
            continue
        if target.rstrip("/") == page_url.rstrip("/"):
            continue
        if parsed.hostname not in {host, "www.dropbox.com", "dropbox.com"}:
            continue
        # The PGO page contains a fixed set of document links, all in this section.
        if not ("dropbox" in (parsed.hostname or "") or "PGO" in title or "suelo" in title.lower()
                or "urban" in title.lower() or "Memoria" in title or "Estudio" in title
                or "Sistemas" in title or "Áreas" in title or "Asentamiento" in title):
            continue
        stable = "brena-baja-pgo-" + hashlib.sha256(target.encode()).hexdigest()[:20]
        records[stable] = {
            "id": stable, "municipio": "Breña Baja", "codigo_ine": "38009",
            "titulo": title, "tipo": "documento de planeamiento", "url": target,
            "inventory_url": page_url, "source": "ayuntamiento",
            "origen": "plan_general_ordenacion", "publication_ready": False,
            "geometry_status": "unavailable",
        }
    return list(records.values())


class BrenaBajaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )

    def backfill_proyectos(self, out_jsonl: Path):
        request = urllib.request.Request(PLANNING_URL, headers={"User-Agent": "homes-municipio-brena-baja/1.0"})
        page = fetch_text(request, timeout=45)
        rows = parse_planning(page)
        if not rows:
            raise ValueError(f"No se encontraron documentos PGO en {PLANNING_URL}")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "municipal_pgo_document_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se ha verificado un registro público municipal de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
