"""Carboneras official notices: Gestiona board plus Diputación legacy mirror."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

GESTIONA_BOARD = "https://carboneras.sedelectronica.es/board/"
DIPALME_ACTIVE = (
    "https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/"
    "VporEntidadCategoria/?OpenView&Count=5000&ExpandView&"
    "RestrictToCategory=Ayuntamiento+de+Carboneras"
)
DIPALME_ARCHIVE = (
    "https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/"
    "VporEntidadCategoria/?OpenView&Count=5000&ExpandView&"
    "RestrictToCategory=Ayuntamiento+de+Carboneras"
)
USER_AGENT = "homes-municipio-carboneras/1.0"


def parse_dipalme_page(page: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse Domino notice rows and return records plus its next-page URL."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    category_path: list[str] = []
    for row in soup.select("tr.domino-viewentry"):
        cells = row.find_all("td", recursive=False)
        if not cells:
            continue
        text = row.get_text(" ", strip=True)
        doc_link = next(
            (a for a in row.select("a[href]") if "?OpenDocument" in a.get("href", "")),
            None,
        )
        if doc_link is None:
            label = row.find(["b", "strong"])
            if label and text:
                level = max(0, len(cells) - 2)
                category_path = category_path[:level]
                category_path.append(label.get_text(" ", strip=True))
            continue
        title = doc_link.get_text(" ", strip=True)
        target = urljoin(page_url, doc_link["href"])
        match = re.search(r"/([0-9a-f]{32})(?:\?|$)", target, re.I)
        document_id = match.group(1).lower() if match else hashlib.sha256(target.encode()).hexdigest()[:32]
        host = urlparse(target).netloc.lower()
        key = "dipalme-carboneras-" + hashlib.sha256(f"{host}|{document_id}".encode()).hexdigest()[:20]
        records.setdefault(key, {
            "id": key,
            "fuente": "dipalme_red_provincial",
            "sede": host,
            "documento_id": document_id,
            "url": target,
            "titulo": title,
            "categoria": category_path[0] if category_path else None,
            "categoria_2": category_path[1] if len(category_path) > 1 else None,
            "categoria_3": category_path[2] if len(category_path) > 2 else None,
        })
    next_anchor = soup.select_one(".domino-view-nav-next a[href]")
    next_url = urljoin(page_url, next_anchor["href"]) if next_anchor else None
    if next_url == page_url:
        next_url = None
    return list(records.values()), next_url


def enrich_dipalme_record(record: dict, html: str) -> dict:
    """Add metadata explicitly exposed by the legacy public detail page."""
    soup = BeautifulSoup(html, "html.parser")
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    published = re.search(r"Publicado:\s*(\d{1,2})/(\d{1,2})/(\d{4})", text, re.I)
    if published:
        day, month, year = (int(value) for value in published.groups())
        record["fecha_publicacion"] = f"{year:04d}-{month:02d}-{day:02d}"
    # Detail pages label the original category and its procedure in this order.
    taxonomy = next(
        (node.get_text(" ", strip=True) for node in soup.find_all(["b", "strong"])
         if " - " in node.get_text(" ", strip=True)),
        "",
    )
    taxonomy_parts = [part.strip() for part in taxonomy.split(" - ") if part.strip()]
    if taxonomy_parts:
        record["categoria"] = taxonomy_parts[0]
    if len(taxonomy_parts) > 1:
        record["procedimiento"] = taxonomy_parts[1]
    if len(taxonomy_parts) > 2:
        record["categoria_3"] = taxonomy_parts[2]
    links = []
    for anchor in soup.select("a[href]"):
        url = urljoin(record["url"], anchor["href"])
        if (urlparse(url).scheme in {"http", "https"} and url != record["url"]
                and re.search(r"\.(?:pdf|docx?|xlsx?|odt|zip)(?:$|\?)", url, re.I)):
            links.append({"titulo": anchor.get_text(" ", strip=True), "url": url})
    if links:
        record["adjuntos"] = links
    # Keep the detail's published text as source description where available.
    title = record.get("titulo", "")
    if title and title in text:
        tail = text.split(title, 1)[1].strip()
        if tail:
            record["descripcion"] = tail[:5000]
    return record


def read_dipalme_pages(fetch, start_url: str = DIPALME_ACTIVE, max_pages: int = 100):
    """Read all Domino pages, stopping safely on loops, caps, or failed fetches."""
    records: dict[str, dict] = {}
    seen_urls: set[str] = set()
    url = start_url
    pages = 0
    truncated = False
    while url and pages < max_pages:
        if url in seen_urls:
            truncated = True
            break
        seen_urls.add(url)
        try:
            body = fetch(url)
        except Exception:
            truncated = True
            break
        if ("Request Rejected" in body or "What code is in the image" in body
                or "Su identificación de soporte" in body):
            truncated = True
            break
        rows, next_url = parse_dipalme_page(body, url)
        if not rows and "VPorEntidadCategoria" not in body:
            # An empty successful board has a Domino view response; a challenge,
            # interstitial, or changed template cannot prove an empty archive.
            truncated = True
            break
        pages += 1
        for row in rows:
            try:
                detail = fetch(row["url"])
                row = enrich_dipalme_record(row, detail)
            except Exception:
                truncated = True
            records.setdefault(row["id"], row)
        if next_url and next_url in seen_urls:
            truncated = True
            break
        url = next_url
    if url and pages >= max_pages:
        truncated = True
    return list(records.values()), pages, truncated


class CarbonerasAyuntamientoAdapter(AyuntamientoAdapter):
    """Union reader for the current Gestiona board and the Dipalme mirror."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Always use the shared reader for the official current Gestiona list.
        current = read_board(board_url or GESTIONA_BOARD)

        def fetch(url: str) -> str:
            response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            if urlparse(response.url).hostname not in {"www.dipalme.org", "dipalme.org"}:
                raise ValueError("Unexpected Diputación redirect")
            return response.text

        legacy, pages, legacy_truncated = read_dipalme_pages(fetch)
        # The Diputación documents a per-entity historical archive. It is an
        # official municipal mirror, but the live endpoint currently rejects access.
        archive_truncated = False
        try:
            archive, archive_pages, archive_truncated = read_dipalme_pages(fetch, DIPALME_ARCHIVE)
            pages += archive_pages
            legacy.extend(archive)
        except Exception:
            archive_truncated = True
        unique = {row["id"]: row for row in current.anuncios}
        unique.update({row["id"]: row for row in legacy})
        return BoardResult(
            board_url=board_url or GESTIONA_BOARD,
            anuncios=list(unique.values()),
            clicks=current.clicks + max(0, pages - 1),
            truncated=current.truncated or legacy_truncated or archive_truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(__import__("json").dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"rows": len(rows), "status": "ok"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
