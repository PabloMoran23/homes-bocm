"""Public Legazpi electronic notice board and planning inventory readers."""
from __future__ import annotations

import hashlib
import json
import re
from collections import deque
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://legazpi.egoitzaelektronikoa.eus/board"
MUNICIPAL_LIST_URL = "https://www.legazpi.eus/es/otros-organismos-publicos/ayuntamientos"
PLANNING_URL = "https://www.legazpi.eus/es/planeamiento-urbanistico/plan-ordenacion-urbana"
PLANNING_REVIEW_URL = "http://legazpiplanorokorra.eus/"
USER_AGENT = "homes-municipio-legazpi/1.0 (public municipal records)"
MAX_PAGES = 100


def _iso_date(value: str) -> str | None:
    value = " ".join((value or "").split())
    for pattern, fmt in ((r"\d{1,2}/\d{1,2}/\d{4}", "%d/%m/%Y"),
                         (r"\d{4}/\d{1,2}/\d{1,2}", "%Y/%m/%d"),
                         (r"\d{4}-\d{2}-\d{2}", "%Y-%m-%d")):
        match = re.search(pattern, value)
        if match:
            try:
                return datetime.strptime(match.group(), fmt).date().isoformat()
            except ValueError:
                return None
    return None


def _record_id(document_id: str | None, fields: dict[str, str], source_url: str) -> str:
    if document_id:
        identity = document_id.lower()
    else:
        identity = "|".join(str(fields.get(key) or "") for key in
                            ("expediente", "titulo", "fecha_publicacion"))
    digest = hashlib.sha256(f"{urlparse(source_url).netloc}|{identity}".encode()).hexdigest()[:24]
    return f"legazpi-notice-{digest}"


def _title_tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", (value or "").lower()))


def _record_tokens(record: dict) -> tuple[set[str], set[str]]:
    return _title_tokens(str(record.get("titulo") or "")), _title_tokens(str(record.get("descripcion") or ""))


def _similar_record(left: dict, right: dict) -> bool:
    for left_text in _record_tokens(left):
        for right_text in _record_tokens(right):
            if left_text and right_text and len(left_text & right_text) / min(len(left_text), len(right_text)) >= .75:
                return True
    return False


def parse_board_page(page: str, page_url: str) -> tuple[list[dict], list[str], bool]:
    """Parse one public board page and return records, next pages and recognition."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.AdvertisementBoardListPanel")
    if table is None:
        return [], [], False
    rows = []
    for row in table.select("tbody tr"):
        cells = {cell.get("class", [""])[0]: cell for cell in row.select("td[class]")}
        name_cell = cells.get("class_name")
        if not name_cell:
            continue
        link = name_cell.select_one("a[href]")
        title = (link.get("title") or link.get_text(" ", strip=True)) if link else name_cell.get_text(" ", strip=True)
        if not title:
            continue
        doc_url = urljoin(page_url, link.get("href")) if link and link.get("href") else page_url
        match = re.search(r"/preview-document/([0-9a-f-]{36})(?:$|[?#])", doc_url, re.I)
        doc_id = match.group(1).lower() if match else None
        def cell_text(css: str) -> str | None:
            cell = cells.get(css)
            value = cell.get_text(" ", strip=True) if cell else ""
            return value or None
        published_raw = cell_text("class_dateFrom")
        rec = {
            "fuente": "legazpi_egoitza_board",
            "sede": urlparse(BOARD_URL).netloc,
            "documento_id": doc_id,
            "url": doc_url,
            "fuente_url": page_url,
            "titulo": title,
            "expediente": cell_text("class_folderCode"),
            "procedimiento": cell_text("class_folderName"),
            "categoria": cell_text("class_boardCategory"),
            "descripcion": cell_text("class_description"),
            "fecha_publicacion": _iso_date(published_raw) if published_raw else None,
            "adjuntos": [{"titulo": title, "url": doc_url}],
        }
        rec["id"] = _record_id(doc_id, rec, page_url)
        rows.append(rec)

    # The current board has a single unpaged active listing. If the official
    # service adds paging, follow every page linked by its pagination widget.
    next_urls: list[str] = []
    for anchor in soup.select('a[rel~="next"], .pagination a[href], .pager a[href], nav[aria-label*=pag] a[href]'):
        href = anchor.get("href")
        if not href or href == "#":
            continue
        label = " ".join([anchor.get_text(" ", strip=True), str(anchor.get("aria-label") or "")]).lower()
        if anchor.get("rel") and "next" in anchor.get("rel") or re.search(r"next|siguiente|hurreng|›|»", label):
            target = urljoin(page_url, href)
            if urlparse(target).netloc == urlparse(BOARD_URL).netloc:
                next_urls.append(target)
    # Some Wicket versions render numbered page links rather than rel=next.
    # Follow the full set in source order so no page is skipped.
    if not next_urls:
        for anchor in soup.select(".pagination a[href], .pager a[href]"):
            href = anchor.get("href")
            if href and href != "#":
                target = urljoin(page_url, href)
                if urlparse(target).netloc == urlparse(BOARD_URL).netloc:
                    next_urls.append(target)
    return rows, list(dict.fromkeys(next_urls)), True


def parse_municipal_list(page: str, page_url: str) -> tuple[list[dict], list[str], bool]:
    """Parse the official municipal website's current notice table."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table .fs-load-more-container")
    if table is None:
        return [], [], False
    rows = []
    for item in table.select("tr.fs-load-more-item"):
        cells = item.select("td")
        if len(cells) < 5:
            continue
        values = []
        for cell in cells:
            for label in cell.select(".fs-thead-stacked"):
                label.decompose()
            values.append(cell.get_text(" ", strip=True))
        title = values[2]
        if not title:
            continue
        link = cells[4].select_one("a[href]")
        if not link:
            continue
        doc_url = urljoin(page_url, link["href"])
        pub = _iso_date(values[0])
        end = _iso_date(values[1])
        rec = {
            "fuente": "legazpi_web_municipal_list",
            "sede": urlparse(page_url).netloc,
            "documento_id": None,
            "url": doc_url,
            "fuente_url": page_url,
            "titulo": title,
            "descripcion": title,
            "ordenante": values[3] or None,
            "fecha_publicacion": None,
            "fecha_inicio": pub,
            "fecha_fin": end,
            "adjuntos": [{"titulo": link.get_text(" ", strip=True) or title, "url": doc_url}],
            "fuentes": [{"url": page_url, "fecha_inicio": pub, "fecha_fin": end}],
        }
        rec["id"] = _record_id(None, rec, page_url)
        rows.append(rec)
    return rows, [], True


class LegazpiAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipality's public electronic notice board."""

    def __init__(self, slug="legazpi", config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.legazpi.eus")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        queue = deque([board_url])
        if board_url.rstrip("/") == BOARD_URL.rstrip("/"):
            queue.append(MUNICIPAL_LIST_URL)
        seen: set[str] = set()
        records: dict[str, dict] = {}
        truncated = False
        while queue and len(seen) < MAX_PAGES:
            url = queue.popleft()
            if url in seen:
                continue
            seen.add(url)
            try:
                response = session.get(url, timeout=40)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                continue
            allowed_hosts = {urlparse(BOARD_URL).netloc, urlparse(MUNICIPAL_LIST_URL).netloc}
            if urlparse(response.url).netloc not in allowed_hosts:
                truncated = True
                continue
            if urlparse(response.url).path.rstrip("/") == "/board":
                page_rows, next_urls, recognized = parse_board_page(response.text, response.url)
            elif response.url.split("?", 1)[0].rstrip("/") == MUNICIPAL_LIST_URL.rstrip("/"):
                page_rows, next_urls, recognized = parse_municipal_list(response.text, response.url)
            else:
                page_rows, next_urls, recognized = [], [], False
            if not recognized:
                truncated = True
                continue
            for record in page_rows:
                tokens = _record_tokens(record)
                duplicate_id = next((key for key, old in records.items()
                                     if any(tokens) and _similar_record(record, old)), None)
                if duplicate_id:
                    old = records[duplicate_id]
                    old.setdefault("fuentes", [{"url": old.get("fuente_url")}])
                    old["fuentes"].extend(record.get("fuentes", [{"url": record.get("fuente_url")}]))
                    old.setdefault("adjuntos", []).extend(
                        item for item in record.get("adjuntos", []) if item not in old["adjuntos"])
                    for field in ("fecha_inicio", "fecha_fin", "ordenante"):
                        if record.get(field) and not old.get(field):
                            old[field] = record[field]
                else:
                    record.setdefault("fuentes", [{"url": record.get("fuente_url")}])
                    records.setdefault(record["id"], record)
            for next_url in next_urls:
                if next_url in seen:
                    truncated = True
                    continue
                if next_url in queue:
                    truncated = True
                    continue
                queue.append(next_url)
        if queue:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()),
                           clicks=max(0, len(seen) - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PLANNING_URL, timeout=40, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        title = soup.select_one("h1")
        if not title or "plan" not in title.get_text(" ", strip=True).lower():
            raise ValueError("Municipal planning inventory page did not expose its expected title")
        row = {
            "id": "legazpi-pgou-review",
            "municipio": "Legazpi",
            "codigo_ine": "20051",
            "titulo": "Revisión del Plan General de Ordenación Urbana de Legazpi",
            "tipo": "planeamiento_urbanistico",
            "url": PLANNING_REVIEW_URL,
            "inventory_url": PLANNING_URL,
            "source": "ayuntamiento",
            "origen": "inventario_municipal_planeamiento",
            "descripcion": "La página municipal indica que se está tramitando la revisión del PGOU actual.",
            "documentos": [{"titulo": "Información de la renovación del PGOU de Legazpi", "url": PLANNING_REVIEW_URL}],
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        return self._write(Path(out_jsonl), [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
