"""Read Cartelle's municipal notice board and official Bandos archive."""
from __future__ import annotations

import hashlib
import re
from collections import deque
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://cartelle.sedelectronica.gal/board/"
BANDOS_URL = "https://www.concellocartelle.es/cc/es/category/bandos/"
EIDOLOCAL_URL = "https://www.eidolocal.gal/guialocal/fichaguia?codigoEELL=32020&tab=4"
USER_AGENT = "homes-municipio-cartelle-anuncios/1.0"
MAX_ARCHIVE_PAGES = 100


def _clean(value: str) -> str:
    return " ".join(unescape(value or "").split())


def _iso_date(value: str) -> str | None:
    match = re.search(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)", value or "")
    if not match:
        return None
    from datetime import date
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_notice_board(page: str, source_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse all rows in the official sede board without filtering categories."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.AdvertisementBoardListPanel")
    if table is None:
        raise ValueError(f"Not Cartelle's public notice board: {source_url}")
    rows = []
    for tr in table.select("tr"):
        title_cell = tr.select_one("td.class_name")
        link = title_cell.select_one('a[href*="/preview-document/"]') if title_cell else None
        title = _clean(title_cell.get_text(" ", strip=True)) if title_cell else ""
        if not title or link is None:
            continue
        cells = {}
        for key in ("folderCode", "folderName", "boardCategory", "description", "dateFrom", "endDate"):
            cell = tr.select_one(f"td.class_{key}")
            if cell:
                cells[key] = _clean(cell.get_text(" ", strip=True))
        document_url = urljoin(source_url, link.get("href", ""))
        document_id = document_url.rstrip("/").rsplit("/", 1)[-1]
        source_id = hashlib.sha256(f"sede|{document_id}".encode()).hexdigest()[:20]
        record: dict[str, Any] = {
            "id": f"cartelle-sede-{source_id}",
            "fuente": "sede_cartelle",
            "sede": urlparse(source_url).netloc,
            "documento_id": document_id,
            "url": document_url,
            "url_fuente": source_url,
            "titulo": title,
        }
        mapping = {
            "folderCode": "expediente",
            "folderName": "procedimiento",
            "boardCategory": "categoria",
            "description": "descripcion",
        }
        record.update({dest: cells[src] for src, dest in mapping.items() if cells.get(src)})
        published = _iso_date(cells.get("dateFrom", ""))
        end = _iso_date(cells.get("endDate", ""))
        if published:
            record["fecha_publicacion"] = published
        if end:
            record["fecha_fin"] = end
        rows.append(record)
    return rows


def parse_bandos_page(page: str, page_url: str = BANDOS_URL) -> tuple[list[dict[str, Any]], list[str]]:
    """Return official Bandos posts and any further archive pages advertised."""
    soup = BeautifulSoup(page, "html.parser")
    articles = soup.select("article")
    if not articles:
        raise ValueError(f"No Bandos archive entries found at {page_url}")
    rows = []
    for article in articles:
        title_link = article.select_one("h2 a[href]") or article.select_one("a[href]")
        if title_link is None:
            continue
        title = _clean(title_link.get_text(" ", strip=True))
        url = urljoin(page_url, title_link.get("href", ""))
        parsed_url = urlparse(url)
        if parsed_url.netloc != "www.concellocartelle.es" or "/cc/es/" not in parsed_url.path:
            continue
        # WordPress's card date omits the year, so it is intentionally not promoted
        # to a publication date. Article pages can later provide an explicit date.
        excerpt_node = article.select_one(".post_excerpt")
        excerpt = _clean(excerpt_node.get_text(" ", strip=True)) if excerpt_node else ""
        categories = [
            _clean(a.get_text(" ", strip=True))
            for a in article.select('a[rel="category tag"]')
            if _clean(a.get_text(" ", strip=True))
        ]
        attachment_links = []
        for anchor in article.select("a[href]"):
            href = urljoin(page_url, anchor.get("href", ""))
            if re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods|jpg|jpeg|png)(?:\?|$)", href, re.I):
                attachment_links.append({"titulo": _clean(anchor.get_text(" ", strip=True)), "url": href})
        post_id = article.get("id", "")
        id_match = re.search(r"post-(\d+)", post_id)
        stable = id_match.group(1) if id_match else hashlib.sha256(url.encode()).hexdigest()[:20]
        row: dict[str, Any] = {
            "id": f"cartelle-web-{stable}",
            "fuente": "web_municipal_bandos",
            "url": url,
            "url_fuente": page_url,
            "titulo": title,
            "categoria": ", ".join(categories) if categories else "Bandos",
        }
        if excerpt:
            row["descripcion"] = excerpt
        if attachment_links:
            row["adjuntos"] = attachment_links
        rows.append(row)

    further = []
    for anchor in soup.select(".pagination a[href]"):
        href = urljoin(page_url, anchor.get("href", ""))
        parsed = urlparse(href)
        if (parsed.netloc == "www.concellocartelle.es"
                and parsed.path.startswith("/cc/es/category/bandos/")
                and re.search(r"/page/\d+/?$", parsed.path)):
            further.append(href)
    return rows, further


def enrich_bandos_record(record: dict[str, Any], page: str) -> dict[str, Any]:
    """Keep the article's full public text and attachment links when exposed."""
    soup = BeautifulSoup(page, "html.parser")
    article = soup.select_one("article")
    if article is None:
        return record
    body = article.select_one(".post_text_inner, .entry-content, .post_content")
    if body is not None:
        # Exclude navigation and repeated title/category metadata.
        for node in body.select("h1, h2, .post_info, .post_more, .sharedaddy, script, style"):
            node.decompose()
        description = _clean(body.get_text(" ", strip=True))
        if description:
            record["descripcion"] = description
    files = []
    for anchor in article.select("a[href]"):
        href = urljoin(record["url"], anchor.get("href", ""))
        if (urlparse(href).netloc in {"www.concellocartelle.es", "concellocartelle.es"}
                and re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods|jpg|jpeg|png)(?:\?|$)", href, re.I)):
            files.append({"titulo": _clean(anchor.get_text(" ", strip=True)), "url": href})
    if files:
        record["adjuntos"] = files
    # Full WordPress timestamp metadata is used only when it documents a date.
    date_value = None
    for meta in soup.select('meta[property="article:published_time"], meta[name="date"]'):
        date_value = meta.get("content")
        if date_value:
            break
    if not date_value:
        time_tag = soup.select_one("time[datetime]")
        date_value = time_tag.get("datetime") if time_tag else None
    match = re.match(r"(\d{4}-\d{2}-\d{2})", str(date_value or ""))
    if match:
        record["fecha_publicacion"] = match.group(1)
    return record


def parse_eidolocal_board(page: str, source_url: str = EIDOLOCAL_URL) -> list[dict[str, Any]]:
    """Parse Cartelle's municipal-specific Xunta/EidoLocal notice-board section."""
    soup = BeautifulSoup(page, "html.parser")
    entries = soup.select(".anuncio-tablon")
    if not entries:
        raise ValueError(f"No Cartelle notice-board entries found at {source_url}")
    rows = []
    for entry in entries:
        title_node = entry.select_one(".tituloTablaNoticia")
        title = _clean(title_node.get_text(" ", strip=True)) if title_node else ""
        if not title:
            continue
        id_match = re.search(r"Anuncio(\d+)", entry.get("id", ""))
        stable = id_match.group(1) if id_match else hashlib.sha256(title.encode()).hexdigest()[:20]
        procedure_node = entry.select_one(".cursivaNoticia")
        description_node = entry.select_one(".descripcion-anuncio")
        date_match = re.search(r"\((\d{1,2})/(\d{1,2})/(\d{4})\)", title)
        row: dict[str, Any] = {
            "id": f"cartelle-eidolocal-{stable}",
            "fuente": "eidolocal_cartelle",
            "url": source_url + f"#Anuncio{stable}",
            "url_fuente": source_url,
            "titulo": title,
            "categoria": "Taboleiro de anuncios",
        }
        if procedure_node:
            procedure = _clean(procedure_node.get_text(" ", strip=True))
            if procedure:
                row["procedimiento"] = procedure
        if description_node:
            description = _clean(description_node.get_text(" ", strip=True))
            if description:
                row["descripcion"] = description
        if date_match:
            from datetime import date
            row["fecha_publicacion"] = date(int(date_match[3]), int(date_match[2]), int(date_match[1])).isoformat()
        rows.append(row)
    return rows


class CartelleAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://cartelle.sedelectronica.gal")

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch: Callable[[str], str] | None = None,
        max_pages: int = MAX_ARCHIVE_PAGES,
    ) -> BoardResult:
        """Read the full sede board and every page linked by the official Bandos archive."""
        if fetch is None:
            session = requests.Session()
            session.headers.update({"User-Agent": USER_AGENT})

            def fetch(url: str) -> str:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                return response.text

        board_html = fetch(board_url)
        records: dict[str, dict[str, Any]] = {}
        for row in parse_notice_board(board_html, board_url):
            records.setdefault(row["id"], row)

        # Xunta-maintained EidoLocal carries a Cartelle-specific notice-board section.
        try:
            for row in parse_eidolocal_board(fetch(EIDOLOCAL_URL)):
                records.setdefault(row["id"], row)
        except Exception:
            # Keep the municipal sources that remain readable and mark the union partial.
            eidolocal_failed = True
        else:
            eidolocal_failed = False

        start = str(self.config.get("bandos_url") or BANDOS_URL)
        queue = deque([start])
        seen_pages: set[str] = set()
        truncated = eidolocal_failed
        while queue:
            if len(seen_pages) >= max_pages:
                truncated = True
                break
            url = queue.popleft()
            if url in seen_pages:
                continue
            seen_pages.add(url)
            try:
                html_page = fetch(url)
                rows, further = parse_bandos_page(html_page, url)
            except Exception:
                # Retain all records already read and signal partial coverage.
                truncated = True
                break
            for row in rows:
                records.setdefault(row["id"], row)
            for next_url in further:
                if next_url not in seen_pages and next_url not in queue:
                    queue.append(next_url)

        # Listing cards preserve the full archive. Read their linked official
        # publication pages too, so article descriptions and attachments are not lost.
        for key, row in list(records.items()):
            if row.get("fuente") != "web_municipal_bandos":
                continue
            try:
                records[key] = enrich_bandos_record(row, fetch(row["url"]))
            except Exception:
                truncated = True

        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=max(0, len(seen_pages) - 1),
            truncated=truncated,
        )

    # This municipality's manifest disables the separate project and licence jobs.
    # Implement the abstract interface so the common registry can instantiate it.
    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
