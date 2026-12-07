"""Saucedilla official notice board and its official municipal archive mirror."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://saucedilla.sedelectronica.es/board/"
MIRROR_URL = "https://www.saucedilla.es/tablon-de-anuncios"
MUNICIPAL_HOST = "www.saucedilla.es"
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
DATE_TEXT = re.compile(r"\b(\d{1,2})\s+([a-záéíóú]+)\s+(\d{4})\b", re.I)
BOP_CODE = re.compile(r"BOP-\d{4}-\d+", re.I)
WORD = re.compile(r"[a-z0-9áéíóúñ]+", re.I)


def _official_url(url: str, base: str) -> str | None:
    target = urljoin(base, url)
    parsed = urlparse(target)
    if parsed.scheme not in {"http", "https"} or parsed.hostname != MUNICIPAL_HOST:
        return None
    return target


def _date_from(text: str) -> str | None:
    match = DATE_TEXT.search(text)
    if not match:
        return None
    month = MONTHS.get(match.group(2).lower())
    if not month:
        return None
    try:
        return date(int(match.group(3)), month, int(match.group(1))).isoformat()
    except ValueError:
        return None


def parse_mirror_listing(page: str, page_url: str = MIRROR_URL) -> tuple[list[dict], str | None]:
    """Return every published card and an optional same-site next page."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict] = {}
    for anchor in soup.select("a.card-title[href]"):
        url = _official_url(anchor["href"], page_url)
        title = anchor.get_text(" ", strip=True)
        match = re.search(r"/content/id/(\d+)", url or "")
        if not url or not title or not match:
            continue
        asset_id = match.group(1)
        records.setdefault(asset_id, {
            "id": f"saucedilla-mirror-{asset_id}",
            "fuente_origen": "saucedilla_municipal_mirror",
            "url": url,
            "titulo": title,
            "documento_id": asset_id,
        })

    next_url = None
    for anchor in soup.select("a[rel~=next][href], .pagination a[href], a[href]"):
        label = " ".join((anchor.get_text(" ", strip=True), anchor.get("aria-label", ""))).lower()
        if anchor.get("rel") and "next" in anchor.get("rel") or re.search(r"siguiente|next|›|»", label):
            candidate = _official_url(anchor["href"], page_url)
            if candidate and candidate != page_url:
                next_url = candidate
                break
    return list(records.values()), next_url


def parse_mirror_detail(page: str, url: str, *, title: str, document_id: str) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one(".asset-full-content") or soup.select_one("article.template-tablon-de-anuncios-detail")
    if content is None:
        raise ValueError(f"El detalle municipal no contiene el anuncio {document_id}")
    text = content.get_text(" ", strip=True)
    result = {
        "id": f"saucedilla-mirror-{document_id}",
        "fuente_origen": "saucedilla_municipal_mirror",
        "url": url,
        "titulo": title,
        "documento_id": document_id,
        "descripcion": text,
    }
    published = _date_from(text)
    if published:
        result["fecha_publicacion"] = published
    attachments = []
    for anchor in content.select("a[href]"):
        target = urljoin(url, anchor["href"])
        parsed = urlparse(target)
        if parsed.scheme in {"http", "https"} and target != url:
            label = anchor.get_text(" ", strip=True)
            attachments.append({"titulo": label or target, "url": target})
    if attachments:
        result["adjuntos"] = attachments
    bop = BOP_CODE.search(title)
    if bop:
        result["referencia_externa"] = bop.group(0).upper()
    return result


def _bop_key(record: dict) -> str | None:
    for value in (record.get("titulo"), record.get("descripcion"), record.get("expediente")):
        match = BOP_CODE.search(str(value or ""))
        if match:
            return match.group(0).upper()
    return None


def _title_key(record: dict) -> str:
    title = BOP_CODE.sub(" ", str(record.get("titulo") or "")).lower()
    return " ".join(WORD.findall(title))


def _merge_sources(board_rows: list[dict], mirror_rows: list[dict]) -> list[dict]:
    """Merge duplicate BOP references while retaining the richer board record."""
    by_bop = {key: i for i, row in enumerate(board_rows) if (key := _bop_key(row))}
    by_title = {key: i for i, row in enumerate(board_rows) if (key := _title_key(row))}
    result = list(board_rows)
    for row in mirror_rows:
        key = _bop_key(row)
        duplicate_index = by_bop.get(key) if key else None
        if duplicate_index is None:
            duplicate_index = by_title.get(_title_key(row))
        if duplicate_index is not None:
            primary = result[duplicate_index]
            primary.setdefault("espejo_url", row["url"])
            if row.get("fecha_publicacion") and not primary.get("fecha_publicacion"):
                primary["fecha_publicacion"] = row["fecha_publicacion"]
            if row.get("adjuntos"):
                primary["adjuntos"] = row["adjuntos"]
            primary.setdefault("descripcion_espejo", row.get("descripcion"))
        else:
            result.append(row)
            if key:
                by_bop[key] = len(result) - 1
    return result


class SaucedillaAyuntamientoAdapter(AyuntamientoAdapter):
    """Use Gestiona for the active board and walk the official municipal archive."""

    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self._get = (config or {}).get("http_get") or requests.get

    def _fetch(self, url: str) -> str:
        response = self._get(url, timeout=30, headers={"User-Agent": "homes-municipio-saucedilla/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(url).hostname:
            raise ValueError(f"Redirección fuera del host oficial: {url}")
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona keeps its session-bound AJAX pagination in the shared reader.
        active = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        mirror: dict[str, dict] = {}
        truncated = active.truncated
        visited: set[str] = set()
        current: str | None = MIRROR_URL
        pages = 0
        while current and current not in visited and pages < 50:
            visited.add(current)
            pages += 1
            try:
                listing_html = self._fetch(current)
                cards, next_url = parse_mirror_listing(listing_html, current)
                if not cards:
                    raise ValueError(f"El archivo municipal no devolvió avisos: {current}")
                for card in cards:
                    if card["id"] in mirror:
                        continue
                    try:
                        detail = self._fetch(card["url"])
                        mirror[card["id"]] = parse_mirror_detail(
                            detail, card["url"], title=card["titulo"], document_id=card["documento_id"]
                        )
                    except Exception:
                        truncated = True
                current = next_url
            except Exception:
                truncated = True
                break
        if current and (current in visited or pages >= 50):
            truncated = True
        rows = _merge_sources(active.anuncios, list(mirror.values()))
        return BoardResult(board_url=board_url, anuncios=rows, clicks=active.clicks, truncated=truncated)

    @staticmethod
    def _empty(path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
