"""Capture the complete currently exposed Fuensalida municipal notice board."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://carpeta.fuensalida.com/eAdmin/Tablon.do?action=inicioTablon"
MIRROR_URL = "https://sede.fuensalida.es/eAdmin/Tablon.do?action=inicioTablon"


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[2]), int(m[1])).isoformat()
    except ValueError:
        return None


def _text(node) -> str:
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True))


def parse_page(content: str | bytes, page_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], str | None]:
    soup = BeautifulSoup(content, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for link in soup.select('a[href*="action=verAnuncio&id="]'):
        href = urljoin(page_url, link["href"])
        m = re.search(r"[?&]id=([A-Za-z0-9_-]+)", href)
        if not m:
            continue
        row = link.find_parent("tr")
        if not row:
            continue
        cells = row.find_all("td", recursive=False)
        if len(cells) < 2:
            continue
        title = _text(cells[1])
        if not title:
            continue
        date_cell = cells[2] if len(cells) > 2 else cells[1]
        period = re.search(r"(\d{1,2}/\d{1,2}/\d{4})\s*-\s*(\d{1,2}/\d{1,2}/\d{4})", _text(date_cell))
        parent = row.find_parent("table")
        heading = parent.find_previous("div", class_="togglet") if parent else None
        category = re.sub(r"\s+\d+$", "", _text(heading)) if heading else None
        # Preserve title and the separately published exposure period.
        full_text = _text(cells[1])
        identifier = m.group(1).lower()
        records[identifier] = {
            "id": "fuensalida-tablon-" + hashlib.sha256(identifier.encode()).hexdigest()[:20],
            "fuente": "tablon_municipal", "url": href, "titulo": title,
            "fecha_inicio_exposicion": _iso(period.group(1)) if period else None,
            "fecha_fin_exposicion": _iso(period.group(2)) if period else None,
            "categoria": category, "descripcion": full_text,
        }
    next_url = None
    for a in soup.select('a[rel="next"], a[href]'):
        if a.get("rel") == ["next"] or _text(a).lower() in {"siguiente", "next", "›", ">"}:
            target = urljoin(page_url, a.get("href", ""))
            if target != page_url and urlparse(target).scheme in {"http", "https"}:
                next_url = target
                break
    return list(records.values()), next_url


class FuensalidaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipality's own electronic notice board."""

    def __init__(self, slug="fuensalida", config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://fuensalida.com/")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-anuncios/1.0"})
        primary_host = urlparse(board_url).hostname
        sources = [board_url]
        if primary_host in {"carpeta.fuensalida.com", "sede.fuensalida.es"}:
            mirror = MIRROR_URL if primary_host == "carpeta.fuensalida.com" else BOARD_URL
            if mirror != board_url:
                sources.append(mirror)
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        pages = 0
        successes = 0
        for source in sources:
            current = source
            visited: set[str] = set()
            source_pages = 0
            while current:
                if current in visited or source_pages >= 100:
                    truncated = True
                    break
                visited.add(current)
                try:
                    response = session.get(current, timeout=30)
                    response.raise_for_status()
                    if urlparse(response.url).hostname != urlparse(source).hostname:
                        raise ValueError("Board redirected outside its official municipal host")
                    rows, next_url = parse_page(response.content, response.url)
                except Exception:
                    truncated = True
                    break
                if not rows:
                    if source_pages == 0:
                        truncated = True
                    break
                for row in rows:
                    records.setdefault(row["id"], row)
                pages += 1
                source_pages += 1
                current = next_url
            if source_pages:
                successes += 1
        if not successes:
            raise ValueError("No official Fuensalida notice board source could be read")
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, pages - successes), truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        return {"count": 0, "disabled": True, "reason": "No reliable municipal planning feed verified"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
