"""Gelves municipal planning inventory and public edict board reader."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

PGOU_URL = "https://www.gelves.es/es/ayuntamiento/pgou/"
PGOM_DOCUMENTS_URL = "https://gelves.nuevoplan.es/documentos/"
BOARD_URL = "https://sede.ayuntamientodegelves.es/tablon-1.0/do/entradaPublica?ine=41044"
BASE_SEDE = "https://sede.ayuntamientodegelves.es"
MAX_BOARD_PAGES = 100
DATE_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2}):(\d{2}))?$")
TOTAL_RE = re.compile(r"Registros:\s*(\d+),\s*mostrando del\s*(\d+)\s*al\s*(\d+)", re.I)


def _iso_date(value: str) -> str | None:
    match = DATE_DMY.fullmatch(" ".join(value.split()))
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups()[:3])
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_board_page(page_html: str, page_url: str) -> tuple[list[dict[str, Any]], list[str], int | None]:
    """Parse one official Tablón page, preserving its original labels."""
    soup = BeautifulSoup(page_html, "html.parser")
    table = soup.select_one("table#row")
    if table is None:
        raise ValueError(f"Gelves board response has no edict table: {page_url}")
    records: list[dict[str, Any]] = []
    for row in table.select("tbody tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td", recursive=False)]
        if len(cells) < 12:
            raise ValueError("Gelves board row has an unexpected number of columns")
        ine, reference, category, document_path, _status, title, origin, published = cells[:8]
        permanent, expiry, published_character = cells[9:12]
        if ine != "41044" or not reference or not document_path or not title:
            raise ValueError("Gelves board row is missing its municipal identity or document")
        document_url = urljoin(BASE_SEDE, document_path)
        rec: dict[str, Any] = {
            "id": f"gelves-edict-{ine}-{reference}",
            "fuente": "tablon_electronico_gelves",
            "sede": urlparse(BASE_SEDE).netloc,
            "codigo_ine": ine,
            "referencia": reference,
            "titulo": title,
            "categoria": category or None,
            "origen": origin or None,
            "fecha_publicacion": _iso_date(published),
            "fecha_fin": _iso_date(expiry),
            "caracter_publicacion": published_character or None,
            "url": document_url,
            "source_url": BOARD_URL,
            "url_permanente": permanent or None,
            "adjuntos": [{"titulo": title, "url": document_url}],
        }
        records.append(rec)
    total_match = TOTAL_RE.search(soup.get_text(" ", strip=True))
    total = int(total_match.group(1)) if total_match else None
    current_page = 1
    if total_match and int(total_match.group(2)) > 1:
        current_page = (int(total_match.group(2)) - 1) // 10 + 1
    next_urls = []
    for link in soup.select('a[title^="Go to page "]'):
        href = link.get("href")
        page_match = re.search(r"[?&]d-16544-p=(\d+)", href or "")
        if href and page_match and int(page_match.group(1)) > current_page:
            next_urls.append(urljoin(page_url, href))
    return records, next_urls, total


def crawl_board(start_url: str, fetch: Callable[[str], str], max_pages: int = MAX_BOARD_PAGES) -> BoardResult:
    """Visit every numbered public page and mark incomplete crawls truncated."""
    pending = [start_url]
    visited: set[str] = set()
    records: dict[str, dict[str, Any]] = {}
    reported_total: int | None = None
    truncated = False
    while pending:
        url = pending.pop(0)
        if url in visited:
            continue
        if len(visited) >= max_pages:
            truncated = True
            break
        try:
            page = fetch(url)
            rows, next_urls, total = parse_board_page(page, url)
        except Exception:
            truncated = True
            break
        visited.add(url)
        if total is not None:
            reported_total = total
        for row in rows:
            records.setdefault(row["id"], row)
        for next_url in next_urls:
            if next_url in visited or next_url in pending:
                continue
            pending.append(next_url)
    if pending:
        truncated = True
    if reported_total is not None and len(records) != reported_total:
        truncated = True
    return BoardResult(board_url=start_url, anuncios=list(records.values()), clicks=len(visited), truncated=truncated)


def _project_record(kind: str, title: str, source_url: str, documents: list[dict[str, str]], description: str = "") -> dict[str, Any]:
    stable = hashlib.sha256((kind + "|" + source_url).encode()).hexdigest()[:16]
    return {
        "id": f"gelves-proyecto-{stable}",
        "municipio": "Gelves",
        "codigo_ine": "41044",
        "titulo": title,
        "tipo": kind,
        "descripcion": description or None,
        "url": source_url,
        "documentos": documents,
        "source": "ayuntamiento",
        "origen": "inventario_municipal_planeamiento",
        "publication_ready": False,
        "geometry_status": "No se publica geometría verificable asociada al inventario documental.",
    }


def parse_planning_inventories(pgou_html: str, pgom_html: str) -> list[dict[str, Any]]:
    """Return the published PGOU and in-progress PGOM with their official files."""
    pgou = BeautifulSoup(pgou_html, "html.parser")
    pgou_docs = []
    for link in pgou.select("a[href]"):
        title = link.get_text(" ", strip=True)
        if title.startswith("Memoria") or title.startswith("Plano"):
            target = urljoin(PGOU_URL, link["href"])
            if urlparse(target).hostname == "www.gelves.es":
                pgou_docs.append({"titulo": title, "url": target})
    pgou_text = pgou.get_text(" ", strip=True)
    summary = next((p.get_text(" ", strip=True) for p in pgou.select("p") if "Plan General de Ordenación Urbana" in p.get_text()), "")
    if not summary:
        summary = "Plan General de Ordenación Urbana vigente; documentación urbanística publicada por el Ayuntamiento."

    pgom = BeautifulSoup(pgom_html, "html.parser")
    pgom_docs = []
    for link in pgom.select('a[href]'):
        href = urljoin(PGOM_DOCUMENTS_URL, link.get("href", ""))
        path = urlparse(href).path
        if not path.lower().endswith(".pdf") or urlparse(href).hostname != "gelves.nuevoplan.es":
            continue
        name = path.rsplit("/", 1)[-1]
        pgom_docs.append({"titulo": name, "url": href})
    # Keep one copy if the page repeats a download link in responsive markup.
    pgom_docs = list({doc["url"]: doc for doc in pgom_docs}.values())
    records = []
    if pgou_docs:
        records.append(_project_record("PGOU vigente", "Plan General de Ordenación Urbana de Gelves (PGOU)", PGOU_URL, pgou_docs, summary))
    if pgom_docs:
        records.append(_project_record("PGOM en tramitación", "Plan General de Ordenación Municipal de Gelves (PGOM)", PGOM_DOCUMENTS_URL, pgom_docs, "Documentos publicados del procedimiento de revisión del planeamiento general municipal."))
    if not records:
        raise ValueError("No planning documents found in the official municipal inventories")
    return records


class GelvesAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_rows(out_jsonl, [], disabled=True, reason="No se verificó un registro público municipal de licencias concedidas.")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write_rows(path: Path, rows: list[dict[str, Any]], **metadata: Any) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), **metadata}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        headers = {"User-Agent": "homes-municipio-gelves/1.0 (public municipal inventory reader)"}
        pages = []
        for url in (PGOU_URL, PGOM_DOCUMENTS_URL):
            response = requests.get(url, timeout=30, headers=headers)
            response.raise_for_status()
            if urlparse(response.url).hostname not in {"www.gelves.es", "gelves.nuevoplan.es"}:
                raise ValueError(f"Unexpected planning inventory redirect: {response.url}")
            pages.append(response.text)
        rows = parse_planning_inventories(*pages)
        result = self._write_rows(out_jsonl, rows)
        return {**result, "sources": [PGOU_URL, PGOM_DOCUMENTS_URL], "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url != BOARD_URL:
            raise ValueError(f"Unexpected Gelves municipal board URL: {board_url}")
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-gelves/1.0 (public read-only municipal capture)"}

        def fetch(url: str) -> str:
            response = session.get(url, timeout=40, headers=headers)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(BASE_SEDE).hostname:
                raise ValueError(f"Unexpected municipal board redirect: {response.url}")
            return response.content.decode(response.encoding or "ISO-8859-1", errors="replace")

        return crawl_board(board_url, fetch)
