"""María: current Gestiona notices and the municipal Dipalme notice mirror."""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

INE = "04063"
GESTIONA_BOARD = "https://sede.maria.es/board/"
DIPALME_ACTIVE = (
    "https://www.maria.es/Servicios/Tablon/Tablon.nsf/"
    "VporEntidadCategoria?OpenView&Count=5000&ExpandView&RestrictToCategory=Ayuntamiento+de+Maria"
)
DIPALME_ARCHIVE = (
    "https://www.maria.es/Servicios/Tablon/tablonarchivado.nsf/"
    "VporEntidadCategoria/?OpenView&Count=5000&ExpandView&RestrictToCategory=Ayuntamiento+de+Maria"
)
CMS_ARCHIVE = "https://www.maria.es/Servicios/cmsdipro/index.nsf/tablon_view_categoria123.xsp?p=Maria"
MAX_LIST_PAGES = 250
MAX_DOCUMENTS = 10000
DATE_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
DOC_PATH = re.compile(r"/Tablon\.nsf/[^/?]+/([0-9a-f]{32})(?:\?|$)", re.I)


def _iso_dmy(value: str | None) -> str | None:
    match = DATE_DMY.fullmatch((value or "").strip())
    if not match:
        return None
    try:
        return date(*(int(x) for x in (match.group(3), match.group(2), match.group(1)))).isoformat()
    except ValueError:
        return None


def _looks_blocked(soup: BeautifulSoup) -> bool:
    text = soup.get_text(" ", strip=True).lower()
    return "what code is in the image" in text or "visitante humano" in text or "please enable javascript to view the page content" in text


def parse_list_page(page: str, page_url: str) -> tuple[list[dict[str, str]], str | None]:
    """Parse Domino notice-document links plus its pagination link."""
    soup = BeautifulSoup(page, "html.parser")
    if _looks_blocked(soup):
        raise ValueError(f"Dipalme denied automated public read at {page_url}")
    if not soup.select("tr.domino-viewentry"):
        raise ValueError(f"Unexpected Dipalme view response at {page_url}")
    rows: dict[str, dict[str, str]] = {}
    for anchor in soup.select('tr.domino-viewentry a[href*="OpenDocument"]'):
        title = anchor.get_text(" ", strip=True)
        target = urljoin(page_url, anchor.get("href", ""))
        match = DOC_PATH.search(urlparse(target).path + ("?" + urlparse(target).query if urlparse(target).query else ""))
        if not title or not match or urlparse(target).hostname != "www.maria.es":
            continue
        rows.setdefault(match.group(1).lower(), {"document_id": match.group(1).lower(), "titulo_lista": title, "url": target})
    next_anchor = soup.select_one("tr.domino-view-nav-next a[href]")
    next_url = urljoin(page_url, next_anchor["href"]) if next_anchor else None
    return list(rows.values()), next_url


def parse_detail(page: str, url: str, listed: dict[str, str], *, source: str = "dipalme") -> dict[str, Any]:
    """Extract explicit metadata from a public Dipalme notice detail page."""
    soup = BeautifulSoup(page, "html.parser")
    if _looks_blocked(soup):
        raise ValueError(f"Dipalme denied public notice detail at {url}")
    lines = [line.strip() for line in soup.get_text("\n", strip=True).splitlines() if line.strip()]
    published = None
    for index, line in enumerate(lines):
        if line.lower().startswith("publicado") and index + 1 < len(lines):
            published = _iso_dmy(lines[index + 1])
            break
    # In the official view, the text after the publication date is the
    # original three-level category path, then the original title and body.
    date_line_index = next((i for i, line in enumerate(lines) if line.lower().startswith("publicado")), None)
    category_path = None
    detail_title = listed["titulo_lista"]
    description = None
    if date_line_index is not None:
        next_index = date_line_index + 2
        if next_index < len(lines):
            category_path = lines[next_index]
        if next_index + 1 < len(lines) and lines[next_index + 1].lower() not in {"adjunto", "tamaño", "descargar"}:
            detail_title = lines[next_index + 1]
        end = next((i for i in range(next_index + 2, len(lines)) if lines[i].lower() == "adjunto"), len(lines))
        body = lines[next_index + 2:end]
        description = "\n".join(body) or None
    attachments: list[dict[str, str]] = []
    for anchor in soup.select("a[href]"):
        href = urljoin(url, anchor.get("href", ""))
        parsed = urlparse(href)
        if parsed.scheme in {"http", "https"} and "/Servicios/Tablon/anexos.nsf/" in parsed.path:
            label = anchor.get_text(" ", strip=True) or "Adjunto"
            item = {"titulo": label, "url": href}
            if item not in attachments:
                attachments.append(item)
    document_id = listed["document_id"]
    record: dict[str, Any] = {
        "id": f"maria-dipalme-{document_id}",
        "fuente": source,
        "origen_fuente": source,
        "sede": "www.maria.es",
        "documento_id": document_id,
        "url": url,
        "titulo": detail_title,
        "fecha_publicacion": published,
        "categoria": category_path,
        "descripcion": description,
        "adjuntos": attachments,
    }
    expediente = re.search(r"(?im)^\s*(?:expediente|referencia)\s*:?\s*(.+)$", "\n".join(lines))
    if expediente:
        record["expediente"] = expediente.group(1).strip()
    return record


class MariaAyuntamientoAdapter(AyuntamientoAdapter):
    """Union reader for María's current board and official Dipalme mirror/archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sede.maria.es")
        self._get: Callable[[str], str] = self._fetch

    def _fetch(self, url: str) -> str:
        response = requests.get(
            url,
            timeout=25,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-maria/1.0")},
        )
        response.raise_for_status()
        if urlparse(response.url).hostname not in {"www.maria.es", "sede.maria.es"}:
            raise ValueError(f"Unexpected redirect while reading official notice source: {response.url}")
        return response.text

    def _read_dipalme(self, first_url: str, source: str) -> tuple[list[dict[str, Any]], int, bool]:
        rows: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        page_url: str | None = first_url
        pages = 0
        truncated = False
        document_urls: list[dict[str, str]] = []
        while page_url:
            if page_url in visited or pages >= MAX_LIST_PAGES:
                truncated = True
                break
            visited.add(page_url)
            pages += 1
            try:
                page = self._get(page_url)
                listed, next_url = parse_list_page(page, page_url)
            except Exception:
                truncated = True
                break
            for item in listed:
                if item["document_id"] not in {x["document_id"] for x in document_urls}:
                    document_urls.append(item)
            if not listed and next_url:
                truncated = True
                break
            page_url = next_url
        if len(document_urls) > MAX_DOCUMENTS:
            document_urls = document_urls[:MAX_DOCUMENTS]
            truncated = True
        for item in document_urls:
            rows.setdefault(
                f"maria-dipalme-{item['document_id']}",
                {
                    "id": f"maria-dipalme-{item['document_id']}",
                    "fuente": source,
                    "origen_fuente": source,
                    "sede": "www.maria.es",
                    "documento_id": item["document_id"],
                    "url": item["url"],
                    "titulo": item["titulo_lista"],
                    "fecha_publicacion": None,
                },
            )
        # Detail pages carry explicit dates, categories and attachments. Fetch
        # them concurrently because the legacy Domino service responds slowly.
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(self._get, item["url"]): item for item in document_urls}
            for future in as_completed(futures):
                item = futures[future]
                try:
                    record = parse_detail(future.result(), item["url"], item, source=source)
                except Exception:
                    truncated = True
                    continue
                rows[record["id"]] = record
        return list(rows.values()), pages, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        union: dict[str, dict[str, Any]] = {}
        visited_pages = 0
        truncated = False
        current_url = board_url or GESTIONA_BOARD
        try:
            current = read_board(current_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
            for row in current.anuncios:
                row["origen_fuente"] = "gestiona"
                union.setdefault(str(row["id"]), row)
            visited_pages += current.clicks + 1
            truncated |= current.truncated
        except Exception:
            truncated = True

        # Dipalme hosts María's dedicated notice board and its official active
        # and archived Domino views. The separate provincial gazette is not used.
        for source_url, source_name in ((DIPALME_ACTIVE, "dipalme"), (DIPALME_ARCHIVE, "dipalme_archivo"), (CMS_ARCHIVE, "dipalme_archivo")):
            rows, pages, source_truncated = self._read_dipalme(source_url, source_name)
            visited_pages += pages
            truncated |= source_truncated
            for row in rows:
                union.setdefault(str(row["id"]), row)
        return BoardResult(board_url=current_url, anuncios=list(union.values()), clicks=visited_pages, truncated=truncated)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
