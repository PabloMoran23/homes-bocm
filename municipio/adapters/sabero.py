"""Capture of Sabero's official municipal web and Gestiona notice boards."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from typing import Any
from urllib.parse import urljoin, urlparse, parse_qs

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

WEB_BOARD = "https://www.aytosabero.es/ayuntamiento/tablon-de-anuncios/index1.html"
SEDE_BOARD = "https://sabero.sedelectronica.es/board/"
WEB_ROOT = "https://www.aytosabero.es"
_DATE = re.compile(r"Fecha de publicación:\s*(.*?)\s*$", re.I)


def parse_web_page(content: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    soup = BeautifulSoup(content, "html.parser")
    records = []
    for link in soup.select('h3 a[href*="/_contenidos/tablon-de-anuncios/"]'):
        title = link.get_text(" ", strip=True)
        if not title:
            continue
        block = link.find_parent("div")
        block_text = block.get_text(" ", strip=True) if block else ""
        found = _DATE.search(block_text)
        date = None
        if found:
            try:
                date = datetime.strptime(found.group(1).strip(), "%a %b %d %H:%M:%S %Z %Y").date().isoformat()
            except ValueError:
                # The Spanish site currently emits English weekday/month names and CEST.
                cleaned = re.sub(r"\s+(?:CET|CEST)\s+", " ", found.group(1).strip())
                try:
                    date = datetime.strptime(cleaned, "%a %b %d %H:%M:%S %Y").date().isoformat()
                except ValueError:
                    pass
        source_url = urljoin(page_url, link["href"])
        attachments = []
        if block:
            for a in block.select('a[href]'):
                target = urljoin(page_url, a["href"])
                if target != source_url and urlparse(target).scheme in ("http", "https"):
                    attachments.append(target)
        records.append({
            "id": "sabero-web-" + hashlib.sha256(source_url.encode()).hexdigest()[:20],
            "fuente": "web_municipal", "url": source_url, "titulo": title,
            "fecha_publicacion": date, "adjuntos": list(dict.fromkeys(attachments)),
        })
    pages = []
    for a in soup.select('a[href*="page="]'):
        target = urljoin(page_url, a["href"])
        if urlparse(target).hostname == urlparse(WEB_BOARD).hostname:
            pages.append(target)
    return records, list(dict.fromkeys(pages))


class SaberoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url=""):
        super().__init__(slug, config, base_url or WEB_ROOT)

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Always capture both linked official boards: the municipal archive and its
        # currently exposed municipal mirror in the Gestiona sede.
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-sabero/1.0"})
        records: dict[str, dict[str, Any]] = {}
        queue = [WEB_BOARD]
        seen_pages: set[str] = set()
        truncated = False
        while queue:
            page_url = queue.pop(0)
            if page_url in seen_pages:
                truncated = True
                continue
            seen_pages.add(page_url)
            try:
                response = session.get(page_url, timeout=30)
                response.raise_for_status()
                rows, next_pages = parse_web_page(response.text, response.url)
            except Exception:
                truncated = True
                continue
            for row in rows:
                records.setdefault(row["id"], row)
            # Follow official pagination links; don't derive page numbers.
            queue.extend(url for url in next_pages if url not in seen_pages and url not in queue)
            if len(seen_pages) >= 100 and queue:
                truncated = True
                break
        try:
            sede = read_board(SEDE_BOARD)
            for row in sede.anuncios:
                row = {**row, "fuente": "sede_electronica", "fuente_tablero": "sede_electronica"}
                records.setdefault(row["id"], row)
            truncated = truncated or sede.truncated
            clicks = sede.clicks
        except Exception:
            truncated = True
            clicks = 0
        rows = [{**row, "fuente_tablero": row.get("fuente", "web_municipal")} for row in records.values()]
        return BoardResult(board_url=WEB_BOARD, anuncios=rows, clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        from pathlib import Path
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True); Path(out_jsonl).write_text('', encoding='utf-8')
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl, state_path): return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl):
        from pathlib import Path
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True); Path(out_jsonl).write_text('', encoding='utf-8')
        return {"status": "disabled", "rows": 0, "reason": "El Ayuntamiento y el Archivo de Planeamiento de Castilla y León enlazan normas y documentos, pero no se verificó un feed fiable de expedientes de planeamiento; la captura de anuncios conserva sus anuncios urbanísticos."}
    def update_proyectos(self, out_jsonl, state_path): return self.backfill_proyectos(out_jsonl)
