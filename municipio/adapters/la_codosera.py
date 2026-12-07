"""Official La Codosera notice archive reader."""
from __future__ import annotations

import hashlib
import re
import time
from dataclasses import dataclass
from datetime import date
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://lacodosera.es/"
BOARD = urljoin(BASE, "tablon.php")
UA = "homes-municipio-la-codosera/1.0"
DMY = re.compile(r"(\d{1,2})-(\d{1,2})-(\d{4})")


def _iso(value: str | None) -> str | None:
    match = DMY.search(value or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _date_text(value: str | None) -> str | None:
    """Convert explicit Spanish long dates appearing on detail pages."""
    months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
              "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
              "octubre": 10, "noviembre": 11, "diciembre": 12}
    match = re.search(r"(\d{1,2})\s+([a-záéíóú]+)\s+(\d{4})", value or "", re.I)
    if not match or match[2].lower() not in months:
        return None
    try:
        return date(int(match[3]), months[match[2].lower()], int(match[1])).isoformat()
    except ValueError:
        return None


def parse_listing(html: str, page_url: str = BOARD) -> tuple[list[dict[str, Any]], list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for link in soup.select("a.abrirModal[href]"):
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if parsed.hostname not in {"lacodosera.es", "www.lacodosera.es"} or not parsed.path.endswith("/ver.php"):
            continue
        doc_id = (parsed.query and re.search(r"(?:^|&)pag=(\d+)", parsed.query))
        if not doc_id:
            continue
        doc_id = doc_id.group(1)
        full = link.get("title", "")
        title = link.get_text(" ", strip=True)
        title = re.sub(r"^\d{1,2}-\d{1,2}-\d{4}\s*\.?\s*", "", title).strip()
        rows.append({"documento_id": doc_id, "titulo": title, "fecha_publicacion": _iso(full),
                     "url": target, "id": f"la-codosera-tabon-{doc_id}", "fuente": "tablon_municipal"})
    pages = []
    for a in soup.select("nav[aria-label='paginacion'] a[href]"):
        target = urljoin(page_url, a["href"])
        if urlparse(target).hostname in {"lacodosera.es", "www.lacodosera.es"} and "/tablon.php" in target:
            pages.append(target)
    return rows, pages


def enrich_detail(record: dict[str, Any], html: str, detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    result = dict(record)
    content = soup.select_one(".descr")
    if content:
        result["descripcion"] = content.get_text(" ", strip=True)
        docs = []
        for a in content.select("a[href]"):
            target = urljoin(detail_url, a["href"])
            if urlparse(target).hostname in {"lacodosera.es", "www.lacodosera.es"}:
                docs.append({"titulo": a.get_text(" ", strip=True), "url": target})
        if docs:
            result["adjuntos"] = docs
    text = soup.get_text(" ", strip=True)
    alta = re.search(r"Fecha de Alta:\s*(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if alta:
        m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", alta[1])
        try:
            result["fecha_alta"] = date(int(m[3]), int(m[2]), int(m[1])).isoformat()
        except ValueError:
            pass
    if not result.get("fecha_publicacion"):
        result["fecha_publicacion"] = _date_text(text)
    result["url"] = detail_url
    return result


class LaCodoseraAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", UA)})
        first = session.get(board_url, timeout=30)
        first.raise_for_status()
        if urlparse(first.url).hostname not in {"lacodosera.es", "www.lacodosera.es"}:
            raise ValueError("Unexpected notice archive redirect")
        initial, nav = parse_listing(first.text, first.url)
        if not initial:
            raise ValueError("Official archive page exposed no notice rows")
        # Numbered links expose the page offsets. Follow every listed offset and
        # discover further links; visited URLs prevent loops and repeated pages.
        queue = [first.url] + [u for u in nav if u != first.url]
        visited: set[str] = set()
        by_id: dict[str, dict[str, Any]] = {}
        truncated = False
        clicks = 0
        while queue:
            url = queue.pop(0)
            if url in visited:
                continue
            visited.add(url)
            try:
                if url == first.url:
                    response = first
                else:
                    time.sleep(float(self.config.get("request_delay_s", 0.35)))
                    response = session.get(url, timeout=30)
                    response.raise_for_status()
                    clicks += 1
                if urlparse(response.url).hostname not in {"lacodosera.es", "www.lacodosera.es"}:
                    raise ValueError("Unexpected pagination redirect")
                rows, next_urls = parse_listing(response.text, response.url)
                if not rows:
                    truncated = True
                    continue
                for next_url in next_urls:
                    if next_url not in visited and next_url not in queue:
                        queue.append(next_url)
                for row in rows:
                    try:
                        time.sleep(float(self.config.get("request_delay_s", 0.35)))
                        detail = session.get(row["url"], timeout=30)
                        detail.raise_for_status()
                        if urlparse(detail.url).hostname not in {"lacodosera.es", "www.lacodosera.es"}:
                            raise ValueError("Unexpected notice detail redirect")
                        row = enrich_detail(row, detail.text, detail.url)
                    except (requests.RequestException, ValueError):
                        truncated = True
                    by_id.setdefault(row["id"], row)
            except (requests.RequestException, ValueError):
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl):
        raise RuntimeError("No verified municipal planning inventory feed")

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        raise RuntimeError("Licences disabled")

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
