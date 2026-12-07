"""Public notice capture for Montiel's official electronic and municipal archives."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://ayuntamientodemontiel.sedelectronica.es/board/"
ARCHIVE_URL = "https://ayuntamientodemontiel.es/documentos.php"
BANDOS_URL = "https://ayuntamientodemontiel.es/bandos.php"
USER_AGENT = "homes-municipio-montiel/1.0"
SPANISH_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
_DATE_NUMERIC = re.compile(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b")
_DATE_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_DATE_SPANISH = re.compile(r"\b(\d{1,2})[- ]([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)[- ](\d{4})\b")


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    iso_match = _DATE_ISO.search(value)
    if iso_match:
        try:
            return date(*(int(part) for part in iso_match.groups())).isoformat()
        except ValueError:
            return None
    match = _DATE_NUMERIC.search(value)
    if match:
        day, month, year = (int(part) for part in match.groups())
    else:
        match = _DATE_SPANISH.search(value)
        if not match:
            return None
        day, month, year = int(match[1]), SPANISH_MONTHS.get(match[2].lower(), 0), int(match[3])
        if not month:
            return None
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _stable_id(source: str, identity: str) -> str:
    digest = hashlib.sha256(f"montiel|{source}|{identity}".encode("utf-8")).hexdigest()[:24]
    return f"montiel-{source}-{digest}"


def parse_archive(html: str, page_url: str = ARCHIVE_URL) -> list[dict[str, Any]]:
    """Parse all archive rows exposed on the municipal archive page."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for article in soup.select("article.document-row"):
        heading = article.select_one("h2")
        link = article.select_one("a.doc-open[href]") or article.select_one("a[href*='uploads/']")
        if not heading or not link:
            continue
        title = heading.get_text(" ", strip=True)
        attachment = urljoin(page_url, link.get("href", ""))
        meta = article.select_one(".doc-meta")
        spans = meta.find_all("span", recursive=False) if meta else []
        category = spans[0].get_text(" ", strip=True) if spans else None
        procedure = spans[1].get_text(" ", strip=True) if len(spans) > 1 else None
        time_tag = meta.select_one("time") if meta else None
        published = _iso_date(time_tag.get_text(" ", strip=True) if time_tag else None)
        paragraph = article.select_one(".doc-main p")
        description = paragraph.get_text(" ", strip=True) if paragraph else None
        rows.append({
            "id": _stable_id("archivo", attachment),
            "fuente": "archivo_municipal",
            "origen_fuente": "archivo_municipal",
            "titulo": title,
            "url": attachment,
            "pagina_fuente": page_url,
            "fecha_publicacion": published,
            "expediente": None,
            "categoria": category,
            "procedimiento": procedure,
            "descripcion": description,
            "adjuntos": [{"titulo": link.get_text(" ", strip=True), "url": attachment}],
        })
    return rows


def parse_bandos(html: str, page_url: str = BANDOS_URL) -> list[dict[str, Any]]:
    """Parse the visible cards of the official municipal Bandos index."""
    soup = BeautifulSoup(html, "html.parser")
    rows = []
    for card in soup.select("article.bm-card"):
        link = card.select_one("a.bm-card-link[href]")
        heading = card.select_one("h2")
        if not link or not heading:
            continue
        title = heading.get_text(" ", strip=True)
        post_url = urljoin(page_url, link.get("href", ""))
        date_node = card.select_one(".bm-date")
        desc_node = card.select_one("p")
        rows.append({
            "id": _stable_id("bando", post_url),
            "fuente": "bandos_municipales",
            "origen_fuente": "bandos_municipales",
            "titulo": title,
            "url": post_url,
            "pagina_fuente": page_url,
            "fecha_publicacion": _iso_date(date_node.get_text(" ", strip=True) if date_node else None),
            "expediente": None,
            "categoria": None,
            "procedimiento": None,
            "descripcion": desc_node.get_text(" ", strip=True) if desc_node else None,
            "adjuntos": [],
        })
    return rows


def _normal_title(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value.casefold())
    ascii_text = "".join(char for char in folded if not unicodedata.combining(char))
    return re.sub(r"[^a-z0-9]+", " ", ascii_text).strip()


def _merge_sources(groups: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """Union sources; retain distinct records within a single source."""
    output: list[dict[str, Any]] = []
    cross_source: dict[tuple[str, str | None], dict[str, Any]] = {}
    source_urls: dict[int, set[str]] = {}
    for group in groups:
        for row in group:
            key = (_normal_title(str(row.get("titulo") or "")), row.get("fecha_publicacion"))
            existing = cross_source.get(key)
            if existing is None or existing.get("fuente") == row.get("fuente"):
                output.append(row)
                cross_source.setdefault(key, row)
                source_urls[id(row)] = {str(row.get("url") or "")}
                continue
            old_links = source_urls.setdefault(id(existing), {str(existing.get("url") or "")})
            new_url = str(row.get("url") or "")
            if new_url:
                old_links.add(new_url)
            existing["source_urls"] = sorted(url for url in old_links if url)
            existing["adjuntos"] = list({
                item.get("url"): item for item in [*(existing.get("adjuntos") or []), *(row.get("adjuntos") or [])]
                if item.get("url")
            }.values())
    return output


class MontielAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://ayuntamientodemontiel.es")
        self._get: Callable[[str], str] = self._fetch

    def _fetch(self, url: str) -> str:
        response = requests.get(url, timeout=40, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if len(response.content) > 12_000_000:
            raise ValueError(f"Respuesta demasiado grande: {url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        groups: list[list[dict[str, Any]]] = []
        truncated = False
        clicks = 0
        try:
            board = read_board(board_url or BOARD_URL)
            groups.append([{**row, "origen_fuente": "gestiona"} for row in board.anuncios])
            clicks += board.clicks
            truncated = truncated or board.truncated
        except Exception:
            # Keep available municipal archive sources if the current board is down.
            truncated = True

        archive_url = str(self.config.get("archive_url") or ARCHIVE_URL)
        try:
            archive_html = self._get(archive_url)
            archive_rows = parse_archive(archive_html, archive_url)
            soup = BeautifulSoup(archive_html, "html.parser")
            advertised = 0
            for label in soup.select(".archive-category-card em"):
                match = re.search(r"(\d+)\s+documentos?", label.get_text(" ", strip=True), re.I)
                if match:
                    advertised += int(match.group(1))
            actual = len(soup.select("article.document-row"))
            # The archive's all-documents page is the exposed archive list; check
            # that every row has a document link and that no list cap appeared.
            if actual != len(archive_rows) or not archive_rows or (advertised and actual < advertised):
                truncated = True
            groups.append(archive_rows)
        except Exception:
            truncated = True

        bandos_url = str(self.config.get("bandos_url") or BANDOS_URL)
        try:
            bandos_html = self._get(bandos_url)
            bandos_rows = parse_bandos(bandos_html, bandos_url)
            if not bandos_rows:
                truncated = True
            for row in bandos_rows:
                try:
                    detail = BeautifulSoup(self._get(row["url"]), "html.parser")
                    publication = detail.select_one(".post-publication")
                    if publication:
                        row["fecha_publicacion"] = _iso_date(publication.get_text(" ", strip=True))
                    category = detail.select_one(".badge")
                    if category:
                        row["categoria"] = category.get_text(" ", strip=True)
                    description = detail.select_one(".post-title-content2")
                    if description:
                        row["descripcion"] = description.get_text(" ", strip=True)
                    details = detail.select_one(".post-details")
                    if details:
                        for attachment in details.select("a[href]"):
                            url = urljoin(row["url"], attachment.get("href", ""))
                            if re.search(r"\.(?:pdf|docx?|xlsx?|odt|zip)(?:$|\?)", url, re.I):
                                row["adjuntos"].append({
                                    "titulo": attachment.get_text(" ", strip=True),
                                    "url": url,
                                })
                except Exception:
                    truncated = True
            # The municipal index currently exposes a fixed set of cards without
            # a next-page link; it cannot certify older Montiel Informa records.
            groups.append(bandos_rows)
            truncated = True
        except Exception:
            truncated = True

        return BoardResult(
            board_url=board_url or BOARD_URL,
            anuncios=_merge_sources(groups),
            clicks=clicks,
            truncated=truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified current planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
