"""Public notice board reader for the Concello de Laxe e-administration site."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.gestiona_board import BoardResult
from municipio.adapters.portal import AyuntamientoAdapter

BOARD_URL = "https://sede.laxe.es/sxc/es/informacion/tablon/index.html"
BASE_HOST = "sede.laxe.es"
DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
EXP = re.compile(r"\bEXP(?:EDIENTE)?\s*:\s*([^\s]+)", re.I)


def _iso(value: str) -> str | None:
    match = DATE.search(value)
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_list_page(document: str, page_url: str) -> tuple[list[dict], list[str]]:
    soup = BeautifulSoup(document, "html.parser")
    rows = []
    for item in soup.select(".noticia"):
        link = item.select_one('h3 a[href]')
        if not link:
            continue
        target = urljoin(page_url, link["href"])
        if urlparse(target).hostname != BASE_HOST or "/informacion/tablon/" not in urlparse(target).path:
            continue
        texts = [p.get_text(" ", strip=True) for p in item.find_all("p")]
        published = next((_iso(x) for x in texts if _iso(x)), None)
        title = next((x for x in texts if x and not _iso(x)), "")
        if not title:
            continue
        identity = urlparse(target).path
        rows.append({
            "id": "laxe-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
            "fuente": "sede_laxe", "url": target, "titulo": title,
            "categoria": link.get_text(" ", strip=True) or None,
            "fecha_publicacion": published,
        })
    pages = []
    for link in soup.select('a[href*="/informacion/tablon/index.html?page="]'):
        target = urljoin(page_url, link["href"])
        if urlparse(target).hostname == BASE_HOST and target not in pages:
            pages.append(target)
    return rows, pages


def enrich_notice(record: dict, document: str, detail_url: str) -> dict:
    soup = BeautifulSoup(document, "html.parser")
    article = soup.select_one(".article")
    text = re.sub(r"\s+", " ", (article or soup).get_text(" ", strip=True))
    record = dict(record)
    record["descripcion"] = text[:4000] or None
    record["expediente"] = None
    record["adjuntos"] = []
    match = EXP.search(text)
    if match:
        record["expediente"] = match.group(1).rstrip(".,;")
    for anchor in soup.select('a[href]'):
        href = urljoin(detail_url, anchor["href"])
        if urlparse(href).hostname == BASE_HOST and ("/downloads/Tablon/" in href or href.lower().endswith(".pdf")):
            record["adjuntos"].append({"titulo": anchor.get_text(" ", strip=True) or None, "url": href})
    record["adjuntos"] = list({a["url"]: a for a in record["adjuntos"]}.values())
    return record


class LaxeAyuntamientoAdapter(AyuntamientoAdapter):
    """The board reader is active; no reliable planning feed was verified."""

    def __init__(self, slug: str = "laxe", config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.concellodelaxe.com")

    def _disabled(self, out_jsonl):
        from pathlib import Path
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl): return self._disabled(out_jsonl)
    def update_licencias(self, out_jsonl, state_path): return self._disabled(out_jsonl)
    def backfill_proyectos(self, out_jsonl): return self._disabled(out_jsonl)
    def update_proyectos(self, out_jsonl, state_path): return self._disabled(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-laxe/1.0"})
        first = session.get(board_url, timeout=40)
        first.raise_for_status()
        if urlparse(first.url).hostname != BASE_HOST:
            raise ValueError(f"Unexpected board redirect: {first.url}")
        rows, pages = parse_list_page(first.text, first.url)
        if not rows:
            raise ValueError(f"Official board returned no recognizable notices: {first.url}")
        # Crawl every page link exposed by the board (normally ten pages / 100 notices).
        visited = {first.url}
        pending = list(pages)
        by_id = {row["id"]: row for row in rows}
        truncated = False
        while pending:
            page = pending.pop(0)
            if page in visited:
                continue
            visited.add(page)
            try:
                response = session.get(page, timeout=40)
                response.raise_for_status()
                if urlparse(response.url).hostname != BASE_HOST:
                    raise ValueError("unexpected pagination redirect")
                found, more = parse_list_page(response.text, response.url)
                if not found:
                    truncated = True
                for row in found:
                    by_id.setdefault(row["id"], row)
                pending.extend(url for url in more if url not in visited and url not in pending)
            except Exception:
                truncated = True
        if pending:
            truncated = True
        for row in by_id.values():
            try:
                detail = session.get(row["url"], timeout=40)
                detail.raise_for_status()
                if urlparse(detail.url).hostname != BASE_HOST:
                    raise ValueError("unexpected notice redirect")
                row.update(enrich_notice(row, detail.text, detail.url))
            except Exception:
                truncated = True
        # The public search UI can locate older notices but does not expose a
        # browsable archive index. Keep this capture partial until that archive
        # can be enumerated without subject/date filtering.
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, len(visited)-1), truncated=True)
