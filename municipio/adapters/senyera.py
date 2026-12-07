"""Official Senyera planning inventory and shared Gestiona notice board reader."""

from __future__ import annotations

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_ROOT = (
    "https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/"
    "4%20VALENCIA/46227%20SENYERA/"
)
PLANNING_USER_AGENT = "homes-municipio-senyera/1.0"
MAX_DIRECTORY_PAGES = 500


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join("".join(self._text).split())))
            self._href = None
            self._text = []


def _directory_links(source: str, url: str) -> list[tuple[str, str]]:
    parser = _Links()
    parser.feed(source)
    result = []
    for href, label in parser.links:
        if not href or href.startswith(("?", "../", "#")) or not href.endswith("/"):
            continue
        target = urljoin(url, href)
        if urlparse(target).netloc != "mediambient.gva.es":
            continue
        result.append((unquote(label.rstrip("/")), target))
    return result


def parse_instrument_directories(section_pages: dict[str, tuple[str, str]]) -> list[dict[str, str]]:
    """Parse instrument folders from official general/deferred index pages."""
    instruments: list[dict[str, str]] = []
    for section_name, (source, section_url) in section_pages.items():
        if section_name not in {"1 P. GENERAL", "2 P. DIFERIDO"}:
            continue
        for label, instrument_url in _directory_links(source, section_url):
            match = re.match(r"(46227-\d+)\s+(.+)", label)
            if not match:
                continue
            instruments.append({
                "registro_id": match.group(1),
                "titulo": match.group(2),
                "seccion": section_name,
                "url": instrument_url,
            })
    return instruments


def _fetch_text(url: str) -> str:
    request = Request(url, headers={"User-Agent": PLANNING_USER_AGENT})
    with urlopen(request, timeout=30) as response:
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise ValueError(f"Planning index exceeds bounded response size: {url}")
        return data.decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def _planning_documents(instrument: dict[str, str], fetch) -> tuple[list[dict[str, str]], int]:
    queue = [instrument["url"]]
    visited: set[str] = set()
    documents: dict[str, dict[str, str]] = {}
    while queue:
        current = queue.pop(0)
        if current in visited:
            continue
        visited.add(current)
        if len(visited) > MAX_DIRECTORY_PAGES:
            raise ValueError("Planning archive exceeded directory-page safety limit")
        source = fetch(current)
        parser = _Links()
        parser.feed(source)
        for href, label in parser.links:
            if not href or href.startswith(("?", "../", "#")):
                continue
            target = urljoin(current, href)
            parsed = urlparse(target)
            if parsed.netloc != "mediambient.gva.es" or not target.startswith(instrument["url"]):
                continue
            if href.endswith("/"):
                queue.append(target)
            elif re.search(r"\.(?:pdf|docx?|xlsx?|zip)$", parsed.path, re.I):
                documents.setdefault(target, {"titulo": label or unquote(parsed.path.rsplit("/", 1)[-1]), "url": target})
    return list(documents.values()), len(visited)


def read_planning_inventory_with_stats(fetch=_fetch_text) -> tuple[list[dict[str, Any]], int]:
    """Crawl every official Senyera instrument folder and retain document links."""
    root = fetch(PLANNING_ROOT)
    pages_visited = 1
    section_pages: dict[str, tuple[str, str]] = {}
    for section, section_url in _directory_links(root, PLANNING_ROOT):
        if section not in {"1 P. GENERAL", "2 P. DIFERIDO"}:
            continue
        section_pages[section] = (fetch(section_url), section_url)
        pages_visited += 1
    instruments = parse_instrument_directories(section_pages)
    records = []
    for instrument in instruments:
        docs, document_pages = _planning_documents(instrument, fetch)
        pages_visited += document_pages
        record_id = "senyera-plan-" + hashlib.sha256(instrument["url"].encode()).hexdigest()[:16]
        records.append({
            "id": record_id,
            "municipio": "Senyera",
            "codigo_ine": "46227",
            "titulo": instrument["titulo"],
            "tipo": "planeamiento_general" if instrument["seccion"] == "1 P. GENERAL" else "planeamiento_diferido",
            "identificador_registro": instrument["registro_id"],
            "url": instrument["url"],
            "inventory_url": PLANNING_ROOT,
            "documentos": docs,
            "source": "Generalitat Valenciana",
            "origen": "registro_autonomico_planeamiento_urbanistico",
            "publication_ready": False,
            "geometry_status": "El registro ofrece documentos, sin geometría vinculada al instrumento",
            "lat": None,
            "lon": None,
            "geometry": None,
        })
    if not records:
        raise ValueError("Official Generalitat register returned no Senyera planning instruments")
    return records, pages_visited


def read_planning_inventory(fetch=_fetch_text) -> list[dict[str, Any]]:
    return read_planning_inventory_with_stats(fetch)[0]


class SenyeraAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter registration required by the municipal manifest."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows, pages_visited = read_planning_inventory_with_stats()
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "pages_visited": pages_visited, "source": PLANNING_ROOT, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("Senyera has no verified public licences inventory")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("Senyera has no verified public licences inventory")

