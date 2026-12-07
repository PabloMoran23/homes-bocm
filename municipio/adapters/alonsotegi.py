"""Readers for Alonsotegi's public municipal notice boards and planning page."""
from __future__ import annotations

import hashlib
import json
import math
import re
import time
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

SPANISH_BOARD = "https://www.alonsotegi.eus/es-ES/Soy-de-alonsotegi/Tablondeanuncios/Paginas/default.aspx"
BASQUE_BOARD = "https://www.alonsotegi.eus/eu-ES/Alonsotegikoa-naiz/Iragarkitaula/Orriak/default.aspx"
PLANNING_URL = "https://www.alonsotegi.eus/es-ES/Ayuntamiento/urbanismo/Paginas/pgou.aspx"
USER_AGENT = "homes-municipio-alonsotegi/1.0"
MAX_PAGES_PER_BOARD = 100

_TOTAL_PATTERNS = (
    re.compile(r"Resultados\s+\d+\s*-\s*\d+\s+de\s+(\d+)", re.I),
    re.compile(r"\d+\s*-\s*\d+\s+.*?guztira\s+(\d+)", re.I),
)
_DATE_IN_FILE = re.compile(r"(?:^|/)(\d{4})(\d{2})(\d{2})[-_]")


def _absolute_http(url: str, base: str) -> str | None:
    target = urljoin(base, url.strip())
    parsed = urlparse(target)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    return target


def _total_count(soup: BeautifulSoup) -> int | None:
    text = soup.select_one("#DeltaPlaceHolderMain")
    value = text.get_text(" ", strip=True) if text else soup.get_text(" ", strip=True)
    for pattern in _TOTAL_PATTERNS:
        match = pattern.search(value)
        if match:
            return int(match.group(1))
    return None


def parse_notice_page(page: str, page_url: str, source: str) -> tuple[list[dict[str, Any]], int | None]:
    """Extract each published board item without applying topic or date filters."""
    soup = BeautifulSoup(page, "html.parser")
    main = soup.select_one("#DeltaPlaceHolderMain")
    if main is None:
        raise ValueError(f"No se encontró el contenido municipal: {page_url}")
    records: dict[str, dict[str, Any]] = {}
    for anchor in main.select("a[href]"):
        href = _absolute_http(anchor.get("href", ""), page_url)
        parsed = urlparse(href or "")
        if not href or "/Tablondeanuncios/Documents/" not in parsed.path and "/Iragarkitaula/Documents/" not in parsed.path:
            continue
        title = anchor.get("title", "")
        title = re.sub(r"^(?:Abrir en una nueva ventana:|Ireki leiho berrian:)", "", title).strip()
        if not title:
            title = anchor.get_text(" ", strip=True)
        if not title:
            continue
        filename = unquote(parsed.path.rsplit("/", 1)[-1])
        normalized_filename = re.sub(r"\.(?:pdf)$", "", filename, flags=re.I)
        normalized_filename = re.sub(r"-(?:cas|eus)$", "", normalized_filename, flags=re.I).casefold()
        identity = f"alonsotegi|{normalized_filename}"
        item_id = "alonsotegi-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
        file_match = _DATE_IN_FILE.search(parsed.path)
        file_date = None
        if file_match:
            y, m, d = (int(value) for value in file_match.groups())
            try:
                date(y, m, d)
            except ValueError:
                pass
            else:
                # The date is present in the official filename, but is not
                # asserted to be a publication date.
                file_date = f"{y:04d}-{m:02d}-{d:02d}"
        records.setdefault(item_id, {
            "id": item_id,
            "fuente": source,
            "url": href,
            "source_url": page_url,
            "titulo": title,
            "archivo": filename,
            "fuentes": [source],
            "adjuntos": [{"titulo": title, "url": href}],
            "source_urls": [page_url],
            **({"fecha_en_nombre_archivo": file_date} if file_date else {}),
        })
    return list(records.values()), _total_count(soup)


def _fetch(url: str, timeout: float = 30) -> str:
    response = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    if urlparse(response.url).hostname != urlparse(url).hostname:
        raise ValueError(f"Redirección inesperada: {url} -> {response.url}")
    return response.text


def _read_board(
    board_url: str,
    source: str,
    *,
    fetch: Callable[[str], str],
    delay_s: float = 0.1,
    max_pages: int = MAX_PAGES_PER_BOARD,
    evidence_dir: Path | None = None,
) -> tuple[list[dict[str, Any]], int, bool]:
    records: dict[str, dict[str, Any]] = {}
    visited: set[str] = set()
    first_html = fetch(board_url)
    first_rows, total = parse_notice_page(first_html, board_url, source)
    expected_pages = math.ceil(total / 5) if total is not None else None
    page_limit = min(expected_pages, max_pages) if expected_pages is not None else max_pages
    truncated = expected_pages is None or expected_pages > max_pages

    for page_number in range(1, page_limit + 1):
        page_url = board_url if page_number == 1 else f"{board_url}?page={page_number}"
        if page_url in visited:
            truncated = True
            break
        visited.add(page_url)
        try:
            body = first_html if page_number == 1 else fetch(page_url)
            rows, observed_total = parse_notice_page(body, page_url, source)
            if observed_total is not None and total is not None and observed_total != total:
                truncated = True
            if page_number > 1 and not rows:
                truncated = True
                break
            for record in rows:
                records.setdefault(record["id"], record)
            if evidence_dir:
                evidence_dir.mkdir(parents=True, exist_ok=True)
                (evidence_dir / f"{source}-page-{page_number:03d}.html").write_text(body, encoding="utf-8")
        except Exception:
            truncated = True
            break
        if page_number < page_limit:
            time.sleep(max(delay_s, 0.0))

    if expected_pages is not None and len(visited) < expected_pages:
        truncated = True
    return list(records.values()), len(visited), truncated


class AlonsotegiAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the Spanish and Basque municipal notice lists and PGOU feed."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        evidence = self.config.get("evidence_dir")
        evidence_dir = Path(evidence) if evidence else None
        fetch = self.config.get("fetch_page") or _fetch
        delay = float(self.config.get("request_delay_s", 0.1))
        sources = (
            (board_url, "alonsotegi-tablero-es"),
            (BASQUE_BOARD, "alonsotegi-tablero-eu"),
        )
        union: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        for url, source in sources:
            rows, count, incomplete = _read_board(
                url, source, fetch=fetch, delay_s=delay, evidence_dir=evidence_dir
            )
            pages += count
            truncated = truncated or incomplete
            for row in rows:
                previous = union.get(row["id"])
                if previous is None:
                    union[row["id"]] = row
                    continue
                # The Spanish and Basque lists are two language editions of
                # the same board. Merge same-named files into one notice while
                # retaining both original attachment and list URLs.
                previous["adjuntos"].extend(
                    attachment for attachment in row["adjuntos"]
                    if attachment["url"] not in {item["url"] for item in previous["adjuntos"]}
                )
                previous["fuentes"] = sorted(set(previous["fuentes"] + row["fuentes"]))
                previous["source_urls"] = list(dict.fromkeys(previous["source_urls"] + row["source_urls"]))
                if source.endswith("-es") and not previous["fuente"].endswith("-es"):
                    previous.update({key: value for key, value in row.items() if key not in {"adjuntos", "fuentes", "source_urls"}})
        return BoardResult(board_url=board_url, anuncios=list(union.values()), clicks=max(0, pages - 2), truncated=truncated)

    @staticmethod
    def parse_planning_page(page: str, source_url: str = PLANNING_URL) -> list[dict[str, Any]]:
        soup = BeautifulSoup(page, "html.parser")
        main = soup.select_one("#DeltaPlaceHolderMain")
        if main is None:
            raise ValueError(f"No se encontró el contenido de planeamiento: {source_url}")
        text = main.get_text(" ", strip=True)
        if "consulta pública" not in text.lower() or "PGOU" not in text:
            raise ValueError("La página municipal ya no expone la consulta del PGOU")
        row_id = "alonsotegi-pgou-revision-consulta"
        return [{
            "id": row_id,
            "municipio": "Alonsotegi",
            "codigo_ine": "48912",
            "titulo": "Revisión del Plan General de Ordenación Urbana (PGOU): consulta pública",
            "tipo": "planeamiento_urbanistico",
            "descripcion": text,
            "url": source_url,
            "inventory_url": source_url,
            "source": "ayuntamiento",
            "origen": "pagina_municipal_pgou",
            "publication_ready": False,
            "geometry_status": "unavailable",
            "documentos": [],
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        page = (self.config.get("fetch_page") or _fetch)(PLANNING_URL)
        rows = self.parse_planning_page(page)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "municipal_pgou_consultation"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
