"""Official Santa Marina del Rey notice and planning sources."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_SITE = "https://www.aytosantamarinadelrey.es"
ARCHIVE_URL = MUNICIPAL_SITE + "/ayuntamiento/tablon-de-anuncios/indexOld.html"
CURRENT_LIST_URL = MUNICIPAL_SITE + "/ayuntamiento/tablon-de-anuncios/"
GESTIONA_BOARD = "https://aytosantamarinadelrey.sedelectronica.es/board"
PLANNING_URL = (
    "https://servicios.jcyl.es/PlanPublica/"
    "searchVPubDocMuniPlau.do?bInfoPublica=N&municipio=159&provincia=24&bIncluirHist=S"
)
INE = "24159"
USER_AGENT = "homes-municipio-santa-marina-del-rey/1.0"
MAX_ARCHIVE_PAGES = 30
MAX_PAGE_BYTES = 2_000_000

_MONTHS = {
    name: n for n, names in enumerate(
        ("jan january ene enero", "feb february feb febrero", "mar march mar marzo",
         "apr april abr abril", "may may mayo", "jun june jun junio",
         "jul july jul julio", "aug august ago agosto", "sep september sep septiembre",
         "oct october oct octubre", "nov november nov noviembre", "dec december dic diciembre"), 1
    ) for name in names.split()
}
_ENGLISH_DATE = re.compile(r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Za-z]+)\s+(\d{1,2})\s+\d{2}:\d{2}:\d{2}\s+(?:CET|CEST|GMT)\s+(\d{4})", re.I)


def _iso_date(value: str) -> str | None:
    match = _ENGLISH_DATE.search(value or "")
    if not match:
        return None
    month = _MONTHS.get(match.group(1).lower())
    if not month:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(2))).isoformat()
    except ValueError:
        return None


def _clean_url(url: str) -> str:
    parsed = urlparse(url)
    path = re.sub(r";jsessionid=[^/?;]+", "", parsed.path, flags=re.I)
    return urlunparse((parsed.scheme, parsed.netloc.lower(), path, "", parsed.query, ""))


def _dedupe_key(row: dict[str, Any]) -> tuple[str, str] | tuple[str, str, str]:
    title = " ".join(str(row.get("titulo") or "").split()).casefold()
    title = "".join(c for c in unicodedata.normalize("NFKD", title) if not unicodedata.combining(c))
    published = str(row.get("fecha_publicacion") or "")
    if title and published:
        return ("title-date", title, published)
    return ("url", str(row.get("url") or ""))


def _safe_get(fetch: Callable[..., Any], url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in {
        "www.aytosantamarinadelrey.es", "servicios.jcyl.es"
    }:
        raise ValueError(f"Unexpected official source URL: {url}")
    response = fetch(url, timeout=30, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    if len(response.content) > MAX_PAGE_BYTES:
        raise ValueError(f"Source page exceeds {MAX_PAGE_BYTES} bytes: {url}")
    return response.text


def parse_archive_page(page_html: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    """Return every notice row on an official archive page and its next page."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows: list[dict[str, Any]] = []
    for heading in soup.select("h3"):
        link = heading.find("a", href=True)
        if not link:
            continue
        detail_url = _clean_url(urljoin(page_url, link["href"]))
        if urlparse(detail_url).hostname != "www.aytosantamarinadelrey.es":
            continue
        parent_text = heading.parent.get_text(" ", strip=True)
        date_match = re.search(r"Fecha de publicación:\s*(.+)$", parent_text, re.I)
        published = _iso_date(date_match.group(1)) if date_match else None
        identity = hashlib.sha256(detail_url.encode("utf-8")).hexdigest()[:20]
        rows.append({
            "id": f"santa-marina-archive-{identity}",
            "fuente": "archivo_municipal",
            "url": detail_url,
            "titulo": link.get_text(" ", strip=True),
            "fecha_publicacion": published,
            "archivo_url": page_url,
        })

    next_url = None
    for link in soup.select("a[href]"):
        if link.get_text(" ", strip=True).lower() in {"siguiente »", "siguiente", "next"}:
            candidate = _clean_url(urljoin(page_url, link["href"]))
            if urlparse(candidate).hostname == "www.aytosantamarinadelrey.es":
                next_url = candidate
                break
    return rows, next_url


def enrich_archive_notice(row: dict[str, Any], page_html: str, detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page_html, "html.parser")
    content = soup.select_one("#content")
    if content is None:
        raise ValueError(f"Official archive detail page lacks #content: {detail_url}")
    heading = content.find("h2")
    if heading:
        row["titulo"] = heading.get_text(" ", strip=True)
    message = content.select_one(".message")
    if message:
        date_match = re.search(r"Fecha de publicación:\s*(.+?)(?:\s+Documentos de descarga|$)", message.get_text(" ", strip=True), re.I)
        if date_match:
            row["fecha_publicacion"] = _iso_date(date_match.group(1)) or row.get("fecha_publicacion")
        docs = message.select("li.descarga a[href]")
        attachments = []
        for link in docs:
            target = _clean_url(urljoin(detail_url, link["href"]))
            if urlparse(target).hostname == "www.aytosantamarinadelrey.es":
                attachments.append({"titulo": link.get_text(" ", strip=True), "url": target})
        if attachments:
            row["adjuntos"] = attachments
        links = []
        for link in content.select("a[href]"):
            target = _clean_url(urljoin(detail_url, link["href"]))
            if urlparse(target).scheme in {"http", "https"}:
                links.append({"titulo": link.get_text(" ", strip=True), "url": target})
        if links:
            row["enlaces"] = links
    description = content.select_one(".basico")
    if description:
        text = description.get_text("\n", strip=True)
        if text:
            row["descripcion"] = text
    return row


def parse_planning_page(page_html: str, source_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Extract the public official planning inventory without inferring dates."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows: list[dict[str, Any]] = []
    for tr in soup.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in tr.find_all(["td", "th"], recursive=False)]
        links = tr.select("a[href]")
        document_link = next((a for a in links if "openDocuIndice.do" in a["href"]), None)
        if not document_link:
            continue
        if len(cells) < 5:
            raise ValueError("Unexpected Junta planning row structure")
        category, kind, publication, agreement, title = cells[:5]
        doc_id = parse_qs(urlparse(document_link["href"]).query).get("cDocId", [""])[0]
        if not doc_id:
            raise ValueError("Junta planning row has no stable document id")
        detail_url = f"https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId={doc_id}"
        file_link = next((a for a in links if "ldoc_files.do" in a["href"]), None)
        file_url = None
        if file_link:
            file_id = parse_qs(urlparse(file_link["href"]).query).get("cDocId", [""])[0]
            if file_id:
                file_url = f"https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId={file_id}"
        published = _parse_numeric_date(publication)
        approved = _parse_numeric_date(agreement)
        rows.append({
            "id": f"santa-marina-planning-{doc_id}",
            "municipio": "Santa Marina del Rey",
            "codigo_ine": INE,
            "titulo": title,
            "tipo": kind,
            "categoria_original": category,
            "fecha_publicacion": published,
            "fecha_acuerdo": approved,
            "url": _clean_url(source_url),
            "url_documento": detail_url,
            "url_archivo": file_url,
            "source": "Junta de Castilla y León",
            "origen": "Archivo de Planeamiento Urbanístico y Ordenación del Territorio",
            "publication_ready": False,
            "geometry_status": "No se publica geometría verificable en esta ficha",
        })
    if not rows:
        raise ValueError("Junta planning inventory returned no named records")
    return rows


def _parse_numeric_date(value: str) -> str | None:
    match = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", value or "")
    if not match:
        return None
    try:
        return date(int(match.group(3)), int(match.group(2)), int(match.group(1))).isoformat()
    except ValueError:
        return None


class SantaMarinaDelReyAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or MUNICIPAL_SITE)
        self._get = (config or {}).get("http_get", requests.get)
        self._planning_url = (config or {}).get("planning_url", PLANNING_URL)

    def read_anuncios(self, board_url: str) -> BoardResult:
        if _clean_url(board_url) != _clean_url(GESTIONA_BOARD):
            raise ValueError(f"Unexpected Gestiona board URL: {board_url}")
        board = read_board(board_url, delay_s=0.4)
        merged: dict[str, dict[str, Any]] = {}
        for notice in board.anuncios:
            merged[notice["id"]] = {**notice, "fuente_original": notice.get("fuente", "gestiona")}
        fingerprints = {_dedupe_key(row) for row in merged.values()}

        visited: set[str] = set()
        page_url: str | None = ARCHIVE_URL
        truncated = board.truncated
        try:
            landing = _safe_get(self._get, CURRENT_LIST_URL)
            if "indexOld.html" not in landing or "sedelectronica.es/board" not in landing:
                truncated = True
        except Exception:
            truncated = True
        while page_url and len(visited) < MAX_ARCHIVE_PAGES:
            page_url = _clean_url(page_url)
            if page_url in visited:
                truncated = True
                break
            visited.add(page_url)
            try:
                listing_html = _safe_get(self._get, page_url)
                notices, next_url = parse_archive_page(listing_html, page_url)
            except Exception:
                truncated = True
                break
            for notice in notices:
                try:
                    detail_html = _safe_get(self._get, notice["url"])
                    notice = enrich_archive_notice(notice, detail_html, notice["url"])
                except Exception:
                    truncated = True
                # De-duplicate only exact source links; distinct historic items
                # may share titles and dates while referring to separate records.
                fingerprint = _dedupe_key(notice)
                if fingerprint in fingerprints:
                    continue
                notice["fuente_original"] = notice.get("fuente", "archivo_municipal")
                merged[notice["id"]] = notice
                fingerprints.add(fingerprint)
            page_url = next_url
        if page_url:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(merged.values()),
                           clicks=board.clicks + max(0, len(visited) - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        html = _safe_get(self._get, self._planning_url)
        rows = parse_planning_page(html, self._planning_url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": self._planning_url,
                "publication_ready": False, "coverage": "official_current_planning_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _disabled_licencias(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled_licencias(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled_licencias(out_jsonl)
