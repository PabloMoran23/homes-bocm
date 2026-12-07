"""Capture Rionansa's official notice board and public municipal archives."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://aytorionansa.sedelectronica.es/board/"
ARCHIVES = {
    "ordenanzas_anuncios": "https://aytorionansa.com/ayuntamiento/ordenanzas-y-anuncios/",
    "empleo_publico": "https://aytorionansa.com/ayuntamiento/empleo-publico/",
}
PLANNING_URL = "https://aytorionansa.com/ayuntamiento/urbanismo/"
DATE_PREFIX = re.compile(r"^\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*[–—-]\s*(.*?)\s*$", re.S)
NEXT_LABELS = {"siguiente", "next", "›", "»", "older posts", "entradas antiguas"}
MAX_ARCHIVE_PAGES = 30
USER_AGENT = "homes-municipio-rionansa/1.0"


def _iso_date(match: re.Match[str]) -> str | None:
    try:
        return datetime(int(match.group(3)), int(match.group(2)), int(match.group(1))).date().isoformat()
    except ValueError:
        return None


def _dated_paragraphs(soup: BeautifulSoup):
    """Yield dated paragraph, title, source date, and adjacent document links."""
    for paragraph in soup.find_all("p"):
        match = DATE_PREFIX.match(paragraph.get_text(" ", strip=True))
        if not match:
            continue
        title = match.group(4).strip()
        if not title:
            continue
        links = []
        for anchor in paragraph.select("a[href]"):
            target = urljoin("https://aytorionansa.com/", anchor["href"])
            links.append({"titulo": anchor.get_text(" ", strip=True) or title, "url": target})
        sibling = paragraph.find_next_sibling()
        while sibling and sibling.name != "p":
            for anchor in sibling.select("a[href]"):
                target = urljoin("https://aytorionansa.com/", anchor["href"])
                links.append({"titulo": anchor.get_text(" ", strip=True) or title, "url": target})
            sibling = sibling.find_next_sibling()
        yield title, _iso_date(match), links


def _archive_records(source_key: str, page_url: str, page_html: str) -> list[dict]:
    soup = BeautifulSoup(page_html, "html.parser")
    records = {}
    for title, date, documents in _dated_paragraphs(soup):
        # A document may be listed twice (or linked by several labels); retain
        # every distinct attachment while keeping a stable notice identity.
        unique_docs = {doc["url"]: doc for doc in documents if urlparse(doc["url"]).scheme in {"http", "https"}}
        doc_list = list(unique_docs.values())
        identity = "|".join((source_key, title, date or "", *(d["url"] for d in doc_list)))
        stable = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
        row = {
            "id": f"rionansa-{source_key}-{stable}",
            "fuente": "archivo_municipal",
            "archivo": source_key,
            "titulo": title,
            "url": doc_list[0]["url"] if doc_list else page_url,
            "pagina_fuente": page_url,
            "fecha_publicacion": date,
            "documentos": doc_list,
        }
        records.setdefault(row["id"], row)
    return list(records.values())


def _next_page(soup: BeautifulSoup, current_url: str) -> str | None:
    for anchor in soup.select("a[href]"):
        label = anchor.get_text(" ", strip=True).lower()
        rel = {str(v).lower() for v in (anchor.get("rel") or [])}
        classes = {str(v).lower() for v in (anchor.get("class") or [])}
        if label in NEXT_LABELS or "next" in rel or "next" in classes:
            target = urljoin(current_url, anchor["href"])
            if urlparse(target).hostname == "aytorionansa.com" and target != current_url:
                return target
    return None


def _planning_records(page_html: str) -> list[dict]:
    """Turn the two named planning instruments into a document inventory."""
    soup = BeautifulSoup(page_html, "html.parser")
    records = {}
    for anchor in soup.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        upper = title.upper()
        if not ("PGOU 2014" in upper or "NORMAS SUBSIDIARIAS DE PLANEAMIENTO MUNICIPAL (1993)" in upper):
            continue
        url = urljoin(PLANNING_URL, anchor["href"])
        if urlparse(url).hostname != "aytorionansa.com":
            continue
        group = "pgou-2014" if "PGOU 2014" in upper else "normas-subsidiarias-1993"
        rec = records.setdefault(group, {
            "id": f"rionansa-plan-{group}",
            "municipio": "Rionansa",
            "codigo_ine": "39063",
            "titulo": "Plan General de Ordenación Urbana (aprobación inicial, 2014)" if group == "pgou-2014" else "Normas Subsidiarias de Planeamiento Municipal (1993)",
            "tipo": "planeamiento_urbanistico",
            "url": url,
            "source": "ayuntamiento",
            "origen": "inventario_documental_urbanismo",
            "publication_ready": False,
            "geometry_status": "unavailable",
            "documentos": [],
        })
        rec["documentos"].append({"titulo": title, "url": url})
    return list(records.values())


class RionansaAyuntamientoAdapter(AyuntamientoAdapter):
    """Gestiona notice board plus the municipality's own announcement archives."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board_result = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        rows = {row["id"]: row for row in board_result.anuncios}
        truncated = board_result.truncated
        pages_visited = 0
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        for source_key, first_url in ARCHIVES.items():
            url = first_url
            seen = set()
            page_number = 0
            while url and url not in seen and page_number < MAX_ARCHIVE_PAGES:
                seen.add(url)
                page_number += 1
                pages_visited += 1
                try:
                    response = session.get(url, timeout=30)
                    response.raise_for_status()
                    if urlparse(response.url).hostname != "aytorionansa.com":
                        raise ValueError(f"unexpected archive redirect: {response.url}")
                    page_html = response.text
                except (requests.RequestException, ValueError):
                    truncated = True
                    break
                for row in _archive_records(source_key, response.url, page_html):
                    rows.setdefault(row["id"], row)
                url = _next_page(BeautifulSoup(page_html, "html.parser"), response.url)
            if url and (url in seen or page_number >= MAX_ARCHIVE_PAGES):
                truncated = True
        return BoardResult(
            board_url=board_result.board_url,
            anuncios=list(rows.values()),
            clicks=board_result.clicks + pages_visited,
            truncated=truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != "aytorionansa.com":
            raise ValueError(f"unexpected planning redirect: {response.url}")
        rows = _planning_records(response.text)
        if not rows:
            raise ValueError("The official urbanism inventory no longer lists verified planning documents")
        self._write(out_jsonl, rows)
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "static_planning_document_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        self._write(out_jsonl, [])
        return {"count": 0, "disabled": True, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
