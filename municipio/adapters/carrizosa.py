"""Carrizosa notice capture: Gestiona current board plus municipal e-tablon archive."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD = "https://carrizosa.sedelectronica.es/board/"
ARCHIVE = "https://carrizosa.es/etablon/"
HEADERS = {"User-Agent": "homes-municipio-carrizosa/1.0"}


def archive_records(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse municipal e-tablon links and expose linked notice pages for crawling."""
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one(".entry-content")
    if content is None:
        raise ValueError(f"No se encuentra el contenido del e-tablón: {page_url}")
    rows: list[dict[str, Any]] = []
    pages: list[str] = []
    for link in content.select("a[href]"):
        title = link.get_text(" ", strip=True)
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname not in {"carrizosa.es", "www.carrizosa.es"}:
            continue
        if not title:
            continue
        if "/wp-content/uploads/" in parsed.path:
            key = "carrizosa-etablon-" + hashlib.sha256(target.encode()).hexdigest()[:20]
            rows.append({"id": key, "fuente": "carrizosa_etablon", "url": target,
                         "titulo": title, "source_url": page_url, "categoria": None,
                         "procedimiento": None, "descripcion": None, "expediente": None,
                         "fecha_publicacion": None, "fecha_fin": None})
        elif parsed.path.rstrip("/") != urlparse(ARCHIVE).path.rstrip("/"):
            pages.append(target)
    return rows, pages


def _pagination_links(page: str, page_url: str) -> list[str]:
    soup = BeautifulSoup(page, "html.parser")
    out = []
    for link in soup.select("a[href]"):
        classes = " ".join(link.get("class", []))
        rel = link.get("rel", [])
        if "next" in classes.split() or "next" in rel:
            target = urljoin(page_url, link["href"])
            if urlparse(target).hostname in {"carrizosa.es", "www.carrizosa.es"}:
                out.append(target)
    return out


def read_archive(fetch: Callable[[str], str] | None = None, *, start_url: str = ARCHIVE) -> BoardResult:
    """Read all e-tablon pages, including notice pages linked from its index."""
    if fetch is None:
        session = requests.Session()
        def fetch(url: str) -> str:
            response = session.get(url, headers=HEADERS, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname not in {"carrizosa.es", "www.carrizosa.es"}:
                raise ValueError("Redirección fuera del sitio municipal")
            return response.text
    queued = [start_url]
    seen: set[str] = set()
    rows: dict[str, dict[str, Any]] = {}
    truncated = False
    while queued:
        url = queued.pop(0)
        if url in seen:
            continue
        if len(seen) >= 100:
            truncated = True
            break
        seen.add(url)
        try:
            page = fetch(url)
        except Exception:
            truncated = True
            continue
        found, linked_pages = archive_records(page, url)
        for row in found:
            rows.setdefault(row["id"], row)
        queued.extend(x for x in linked_pages + _pagination_links(page, url) if x not in seen and x not in queued)
    return BoardResult(board_url=start_url, anuncios=list(rows.values()), clicks=max(0, len(seen)-1), truncated=truncated)


class CarrizosaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        live = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        archive = read_archive()
        combined = {row["id"]: row for row in live.anuncios}
        combined.update({row["id"]: row for row in archive.anuncios})
        return BoardResult(board_url=board_url, anuncios=list(combined.values()),
                           clicks=live.clicks + archive.clicks,
                           truncated=live.truncated or archive.truncated)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True); Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público fiable de licencias"}
    def update_licencias(self, out_jsonl: Path, state_path: Path): return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True); Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un feed fiable de planeamiento; la página Planeamiento General solo ofrece enlaces documentales sin inventario estructurado"}
    def update_proyectos(self, out_jsonl: Path, state_path: Path): return self.backfill_proyectos(out_jsonl)
