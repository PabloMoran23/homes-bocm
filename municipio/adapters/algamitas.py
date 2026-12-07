"""Public eTablón and PBOM feeds for Algámitas (Sevilla)."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.algamitas.es/tablon-1.0/do/entradaPublica?ine=41008"
MIRROR_BOARD_URL = "https://portalag.dipusevilla.es/tablon-1.0/do/entradaPublica?ine=41008"
PBOM_URL = "https://algamitas.es/es/municipio/pbom/"
BOARD_HOSTS = {"sede.algamitas.es", "portalag.dipusevilla.es"}
SITE_HOST = "algamitas.es"
USER_AGENT = "homes-municipio-anuncios/1.0"
MAX_BOARD_PAGES = 60
MAX_PBOM_PAGES = 100


def _text(node) -> str:
    return re.sub(r"\s+", " ", node.get_text(" ", strip=True)) if node else ""


def _iso_date(value: str) -> str | None:
    value = (value or "").strip()
    for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_board_page(page: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse all rows in an INPRO eTablón page and any explicit next-page link."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.displaytag")
    if table is None:
        empty = "NO SE HAN ENCONTRADO ELEMENTOS" in _text(soup).upper()
        if empty:
            return [], None
        raise ValueError(f"{page_url}: response is not a recognizable eTablón listing")

    records = []
    for row in table.select("tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 12:
            continue
        values = [_text(cell) for cell in cells]
        ine, reference = values[0], values[1]
        if ine != "41008" or not reference:
            continue
        title = values[5] or values[2]
        relative_doc = values[3]
        document_url = urljoin(page_url, relative_doc) if relative_doc else page_url
        if urlparse(document_url).hostname not in BOARD_HOSTS:
            raise ValueError(f"Unexpected eTablón document host: {document_url}")
        publication = _iso_date(values[7])
        expiry = _iso_date(values[10])
        identity = f"{ine}-{reference}"
        rec = {
            "id": f"algamitas-etablon-{identity}",
            "fuente": "etablon_inpro_algamitas",
            "sede": urlparse(document_url).hostname,
            "documento_id": identity,
            "expediente": reference,
            "titulo": title,
            "categoria": values[2] or None,
            "procedimiento": values[6] or None,
            "descripcion": values[5] or None,
            "fecha_publicacion": publication,
            "fecha_fin": expiry,
            "url": document_url,
            "url_permanente": (
                urljoin(page_url, "/tablon-1.0/servlet/obtenerDocumentoUrlPermanente?pid=" + values[9])
                if values[9] else None
            ),
            "adjuntos": [{"titulo": title, "url": document_url}],
            "estado_diligencia": values[4] or None,
            "codigo_publicacion": values[11] or None,
        }
        records.append(rec)

    next_page = None
    for link in soup.select("a[href]"):
        label = _text(link).lower()
        rel = {str(v).lower() for v in (link.get("rel") or [])}
        target = urljoin(page_url, link["href"])
        if ("next" in rel or "siguiente" in label or "siguiente" in link.get("title", "").lower()):
            if urlparse(target).hostname == urlparse(page_url).hostname:
                next_page = target
                break
    return records, next_page


def read_board_pages(board_url: str, fetch_page, *, max_pages: int = MAX_BOARD_PAGES) -> BoardResult:
    """Read every exposed page; flag failed pages, loops and page caps as partial."""
    by_id: dict[str, dict] = {}
    visited: set[str] = set()
    current = board_url
    truncated = False
    pages = 0
    while current and pages < max_pages:
        canonical = current
        if canonical in visited:
            truncated = True
            break
        visited.add(canonical)
        try:
            body = fetch_page(current)
            rows, next_page = parse_board_page(body, current)
        except Exception:
            if pages == 0:
                raise
            truncated = True
            break
        pages += 1
        for row in rows:
            by_id.setdefault(row["id"], row)
        if next_page in visited:
            truncated = True
            break
        current = next_page
    if current and pages >= max_pages:
        truncated = True
    return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, pages - 1), truncated=truncated)


def _pbom_documents(page: str, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(page, "html.parser")
    docs = []
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        parsed = urlparse(href)
        if parsed.hostname != SITE_HOST or not parsed.path.lower().endswith(".pdf"):
            continue
        docs.append({"titulo": _text(anchor), "url": href})
    next_url = None
    for anchor in soup.select("a[href]"):
        if _text(anchor).lower() == "siguiente":
            candidate = urljoin(page_url, anchor["href"])
            if urlparse(candidate).hostname == SITE_HOST:
                next_url = candidate
                break
    if not docs:
        raise ValueError(f"{page_url}: no PBOM documents found")
    return docs, next_url


def read_pbom(fetch_page, *, max_pages: int = MAX_PBOM_PAGES) -> tuple[list[dict], list[str], bool]:
    documents: dict[str, dict] = {}
    visited_urls: set[str] = set()
    fingerprints: set[str] = set()
    page_urls: list[str] = []
    current: str | None = PBOM_URL
    truncated = False
    while current and len(page_urls) < max_pages:
        if current in visited_urls:
            truncated = True
            break
        visited_urls.add(current)
        page_urls.append(current)
        page = fetch_page(current)
        docs, next_url = _pbom_documents(page, current)
        fingerprint = hashlib.sha256("\n".join(sorted(d["url"] for d in docs)).encode()).hexdigest()
        if fingerprint in fingerprints:
            truncated = True
            break
        fingerprints.add(fingerprint)
        for document in docs:
            documents.setdefault(document["url"], document)
        if next_url in visited_urls:
            truncated = True
            break
        current = next_url
    if current and len(page_urls) >= max_pages:
        truncated = True
    if not documents:
        raise ValueError("PBOM feed returned no documents")
    return list(documents.values()), page_urls, truncated


class AlgamitasAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal notice-board reader and PBOM document inventory."""

    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://algamitas.es")

    @staticmethod
    def _fetch(url: str) -> str:
        response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if response.url.split("/", 3)[2] != urlparse(url).netloc:
            raise ValueError(f"Unexpected redirect: {url} -> {response.url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url != BOARD_URL:
            # Permit the configured canonical endpoint and equivalent query ordering.
            parsed = urlparse(board_url)
            if parsed.hostname not in BOARD_HOSTS or parsed.path != "/tablon-1.0/do/entradaPublica" or parse_qs(parsed.query).get("ine") != ["41008"]:
                raise ValueError(f"Unexpected Algámitas eTablón URL: {board_url}")
        source_urls = [board_url]
        mirror_url = MIRROR_BOARD_URL if "portalag.dipusevilla.es" not in board_url else BOARD_URL
        if mirror_url != board_url:
            source_urls.append(mirror_url)
        combined: dict[str, dict] = {}
        clicks = 0
        truncated = False
        for source_url in source_urls:
            try:
                result = read_board_pages(source_url, self._fetch)
                clicks += result.clicks
                truncated = truncated or result.truncated
                for record in result.anuncios:
                    existing = combined.get(record["id"])
                    if existing:
                        mirrors = set(existing.get("mirror_urls", []))
                        mirrors.add(record["url"])
                        existing["mirror_urls"] = sorted(mirrors)
                    else:
                        record["mirror_urls"] = [record["url"]]
                        combined[record["id"]] = record
            except Exception:
                # Preserve readable official source results, but expose a failed mirror.
                truncated = True
        if not combined and truncated:
            raise ValueError("All official Algámitas eTablón sources failed")
        return BoardResult(board_url=board_url, anuncios=list(combined.values()), clicks=clicks, truncated=truncated)

    def _write_projects(self, out_jsonl: Path) -> dict:
        documents, pages, truncated = read_pbom(self._fetch)
        key = "algamitas-pbom-41008"
        row = {
            "id": key,
            "municipio": "Algámitas",
            "codigo_ine": "41008",
            "titulo": "Plan Básico de Ordenación Municipal de Algámitas",
            "tipo": "planeamiento_urbanistico",
            "url": PBOM_URL,
            "source": "ayuntamiento",
            "origen": "inventario_municipal_pbom",
            "documentos": documents,
            "pages_visited": pages,
            "coverage_truncated": truncated,
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"count": 1, "documents": len(documents), "pages_visited": len(pages), "truncated": truncated, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_projects(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "Licencias no habilitadas; no se ha verificado un registro municipal de licencias"}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_empty(out_jsonl)
