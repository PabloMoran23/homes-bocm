"""Public municipal notice boards and planning documents for Costitx."""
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
from municipio.gestiona_board import BoardResult, read_board


MUNICIPAL_BOARD = "https://costitx.sedelectronica.es/board/"
ARCHIVE_URL = "https://ajcostitx.net/ca/anuncis"
URBANISME_URL = "https://ajcostitx.net/ca/urbanisme"
PLANNING_ARCHIVE_URL = "https://muib.caib.es/mapurbibfront/normativa.jsp?identitat=290840"
BOIB_NNSS_URL = "https://www.caib.es/eboibfront/pdf/ca/2017/21/971123"
USER_AGENT = "homes-municipio-costitx/1.0"
_DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")


def _iso(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    try:
        day, month, year = (int(part) for part in match.groups())
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _stable_id(source: str, document: str) -> str:
    digest = hashlib.sha256(f"{source}|{document}".encode("utf-8")).hexdigest()[:24]
    return f"costitx-{source}-{digest}"


def parse_archive_page(page: str, page_url: str = ARCHIVE_URL) -> tuple[list[dict[str, str]], list[str]]:
    """Return notice links and discovered archive pagination links."""
    soup = BeautifulSoup(page, "html.parser")
    notices: dict[str, dict[str, str]] = {}
    for anchor in soup.select('a[href*="/ca/anuncis/"]'):
        url = urljoin(page_url, anchor["href"]).split("#", 1)[0]
        if urlparse(url).hostname != "ajcostitx.net" or url.rstrip("/") == ARCHIVE_URL.rstrip("/"):
            continue
        title = anchor.get_text(" ", strip=True)
        title = re.sub(r"\s+", " ", title).strip()
        if title:
            notices.setdefault(url, {"titulo": title, "url": url})
    pages: list[str] = []
    for anchor in soup.select(".pager a[href], a[rel~=next]"):
        href = urljoin(page_url, anchor.get("href", ""))
        if urlparse(href).hostname == "ajcostitx.net" and "/ca/anuncis" in urlparse(href).path:
            pages.append(href)
    return list(notices.values()), pages


def parse_archive_detail(page: str, url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    article = soup.select_one("article.advertisement-detail") or soup.select_one("main article")
    if article is None:
        raise ValueError(f"No s'ha trobat la fitxa de l'anunci: {url}")
    # Drupal's page title is outside the article; article h2 headings such as
    # "Documents adjunts" are section labels and must not replace the notice title.
    heading = soup.select_one("main h1") or article.select_one("h1")
    title = heading.get_text(" ", strip=True) if heading else ""
    content = article.get_text(" ", strip=True)
    published = None
    for label in ("Data de publicació", "Fecha de publicación"):
        match = re.search(re.escape(label) + r"\s*[:]?\s*(\d{1,2}/\d{1,2}/\d{4})", content, re.I)
        if match:
            published = _iso(match.group(1))
            break
    attachments: dict[str, dict[str, str]] = {}
    for anchor in article.select("a[href]"):
        href = urljoin(url, anchor["href"])
        if urlparse(href).hostname != "ajcostitx.net":
            continue
        if "/files/" not in urlparse(href).path:
            continue
        name = anchor.get_text(" ", strip=True) or Path(urlparse(href).path).name
        attachments.setdefault(href, {"titulo": name, "url": href})
    return {
        "titulo": title,
        "fecha_publicacion": published,
        "adjuntos": list(attachments.values()),
        "descripcion": content,
    }


class CostitxAyuntamientoAdapter(AyuntamientoAdapter):
    """Reader for the municipal Gestiona board and Ajuntament notice archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self._get = (config or {}).get("fetch") or self._fetch

    @staticmethod
    def _fetch(url: str) -> str:
        response = requests.get(url, timeout=35, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Return the deduplicated union of both official municipal boards."""
        primary = read_board(board_url)
        by_id = {row["id"]: row for row in primary.anuncios}
        truncated = primary.truncated
        current = ARCHIVE_URL
        seen_pages: set[str] = set()
        visited = 0
        while current:
            canonical = current.split("#", 1)[0]
            if canonical in seen_pages or visited >= 100:
                truncated = True
                break
            seen_pages.add(canonical)
            visited += 1
            try:
                page = self._get(canonical)
            except Exception:
                truncated = True
                break
            listings, page_links = parse_archive_page(page, canonical)
            for listing in listings:
                try:
                    detail = parse_archive_detail(self._get(listing["url"]), listing["url"])
                except Exception:
                    truncated = True
                    detail = {}
                title = detail.get("titulo") or listing["titulo"]
                document_id = urlparse(listing["url"]).path.rstrip("/").rsplit("/", 1)[-1]
                rec = {
                    "id": _stable_id("ajcostitx", document_id),
                    "fuente": "ajuntament_costitx",
                    "sede": "ajcostitx.net",
                    "url": listing["url"],
                    "titulo": title,
                    "fecha_publicacion": detail.get("fecha_publicacion"),
                    "descripcion": detail.get("descripcion"),
                    "adjuntos": detail.get("adjuntos", []),
                }
                by_id.setdefault(rec["id"], rec)
            if not page_links:
                current = ""
            else:
                unseen = [url for url in page_links if url.split("#", 1)[0] not in seen_pages]
                current = unseen[0] if unseen else ""
                if not current and any(url.split("#", 1)[0] in seen_pages for url in page_links):
                    truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=primary.clicks + max(0, visited - 1),
            truncated=truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def _planning_records(self) -> list[dict[str, Any]]:
        # Official municipal listing and the BOIB publication identify the currently
        # verifiable general instrument; this record is not a license or work permit.
        return [{
            "id": "costitx-planejament-nnss-2017",
            "municipio": "Costitx",
            "titulo": "Revisió i adaptació de les Normes subsidiàries de Costitx al Pla Territorial Insular de Mallorca",
            "tipo": "planeamiento_urbanistico",
            "fecha_publicacion": "2017-02-18",
            "url": BOIB_NNSS_URL,
            "documentos": [
                {"titulo": "Publicació de les Normes Subsidiàries al BOIB núm. 21", "url": BOIB_NNSS_URL},
                {"titulo": "Fitxa municipal de normativa del MUIB", "url": PLANNING_ARCHIVE_URL},
                {"titulo": "NNSS vigent i compliment de prescripció 12", "url": "https://ajcostitx.net/ca/arxius-i-documents/nnss-vigent"},
            ],
            "source": "ayuntamiento",
            "origen": "planejament_municipal_verificat",
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
