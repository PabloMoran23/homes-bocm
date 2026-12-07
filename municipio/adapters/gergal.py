"""Public announcement boards for Gérgal.

The current electronic seat is readable anonymously. The municipality also
publishes a categorized board and historical archive on Diputación's CMSDIPRO
service; those endpoints are attempted as official mirrors and failures are
reported as a truncated capture.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.gergal.es/board"
LEGACY_LISTS = (
    "https://www.gergal.es/Servicios/cmsdipro/index.nsf/tablon_view_categoria123.xsp?p=Gergal",
    "https://www.gergal.es/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?p=Gergal",
)
USER_AGENT = "homes-municipio-gergal/1.0 (public notice capture)"
_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_CREATED = re.compile(r"\b(\d{1,2})-([a-záéíóú]{3})-(\d{4})(?:\s+(\d{2}:\d{2}:\d{2}))?\b", re.I)
_MONTHS = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
           "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12}
_LEGACY_DETAIL = re.compile(r"/tablon\.xsp\?[^#]*documentId=", re.I)


def _iso(value: str) -> str | None:
    match = _DATE.search(value)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _identity_text(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(char for char in value if not unicodedata.combining(char))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", value).split())


def _stable_id(title: str, expediente: str | None, published: str | None, source_doc_id: str | None = None) -> str:
    if source_doc_id:
        safe_id = re.sub(r"[^a-zA-Z0-9-]+", "-", source_doc_id).strip("-")
        return "gergal-anuncio-" + safe_id
    source_key = "|".join((_identity_text(title), _identity_text(expediente or ""), published or ""))
    return "gergal-anuncio-" + hashlib.sha256(source_key.encode("utf-8")).hexdigest()[:20]


def _dedup_key(record: dict[str, Any]) -> str:
    return "|".join((_identity_text(record.get("titulo", "")),
                     _identity_text(record.get("expediente") or ""),
                     record.get("fecha_publicacion") or ""))


def _date_cell(value: str) -> str | None:
    return _iso(value)


def _creation_date(value: str) -> str | None:
    match = _CREATED.search(value)
    if not match or match.group(2).casefold() not in _MONTHS:
        return None
    day, month, year = int(match.group(1)), _MONTHS[match.group(2).casefold()], int(match.group(3))
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_seat_board(page: str, board_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse one public seat-board page and return records and next-page links."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.AdvertisementBoardListPanel")
    if table is None:
        raise ValueError("La respuesta de la sede no contiene el listado público de anuncios")
    headers = [th.get_text(" ", strip=True).casefold() for th in table.select("thead th")]
    records: list[dict[str, Any]] = []
    for row in table.select("tbody tr"):
        cells = row.find_all("td", recursive=False)
        if not cells:
            continue
        values = {headers[i]: cell.get_text(" ", strip=True)
                  for i, cell in enumerate(cells) if i < len(headers)}
        link = cells[0].select_one("a[href]")
        title = (link.get_text(" ", strip=True) if link else cells[0].get_text(" ", strip=True))
        if not title:
            continue
        url = urljoin(board_url, link["href"]) if link else board_url
        attachments = []
        for anchor in row.select("a[href]"):
            target = urljoin(board_url, anchor["href"])
            if target != url:
                attachments.append({"titulo": anchor.get_text(" ", strip=True), "url": target})
        expediente = values.get("expediente") or None
        published = _date_cell(values.get("fecha de publicación", ""))
        source_doc_id = url.rsplit("/", 1)[-1] if "/preview-document/" in url else None
        records.append({
            "id": _stable_id(title, expediente, published, "sede-" + source_doc_id if source_doc_id else None),
            "documento_id": source_doc_id,
            "fuente": "sede_electronica_gergal",
            "sede": urlparse(board_url).netloc,
            "url": url,
            "url_tablero": board_url,
            "titulo": title,
            "expediente": expediente,
            "procedimiento": values.get("procedimiento") or None,
            "categoria": values.get("categoría") or values.get("categoria") or None,
            "descripcion": values.get("descripción") or values.get("descripcion") or None,
            "fecha_publicacion": published,
            "adjuntos": attachments,
        })

    next_urls: list[str] = []
    for anchor in soup.select('a[rel="next"], a[aria-label*="iguiente" i], a[title*="iguiente" i]'):
        href = anchor.get("href")
        if href:
            next_urls.append(urljoin(board_url, href))
    for anchor in soup.select("a[href]"):
        label = " ".join((anchor.get_text(" ", strip=True), anchor.get("title", ""))).casefold()
        if label in {"siguiente", "next", "siguiente página", "página siguiente"}:
            next_urls.append(urljoin(board_url, anchor["href"]))
    return records, list(dict.fromkeys(next_urls))


def parse_legacy_detail(page: str, url: str) -> dict[str, Any] | None:
    """Extract a municipal CMSDIPRO notice detail when its public page is available."""
    soup = BeautifulSoup(page, "html.parser")
    title_node = soup.select_one("h1") or soup.select_one("h2")
    title = title_node.get_text(" ", strip=True) if title_node else ""
    if not title or "human" in soup.get_text(" ", strip=True).casefold() and "visitor" in soup.get_text(" ", strip=True).casefold():
        return None
    text = soup.get_text(" ", strip=True)
    date_match = re.search(r"Publicado:\s*(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    category = None
    category_node = soup.select_one(".breadcrumb, .breadcrumbs, nav[aria-label*=breadcrumb i]")
    if category_node:
        category = category_node.get_text(" / ", strip=True)
    docs = []
    for anchor in soup.select('a[href]'):
        href = urljoin(url, unescape(anchor["href"]))
        if urlparse(href).hostname in {"www.gergal.es", "www.dipalme.org"} and "/anexos.nsf/" in href:
            docs.append({"titulo": anchor.get_text(" ", strip=True), "url": href})
    expediente_match = re.search(r"(?:Expediente|Expte\.?):\s*([^|]+)", text, re.I)
    published = _iso(date_match.group(1)) if date_match else None
    doc_id = re.search(r"documentId=([^&]+)", url, re.I)
    return {
        "id": _stable_id(title, expediente_match.group(1).strip() if expediente_match else None, published,
                          "dipalme-" + doc_id.group(1) if doc_id else None),
        "documento_id": doc_id.group(1) if doc_id else None,
        "fuente": "tablon_municipal_dipalme",
        "sede": urlparse(url).netloc,
        "url": url,
        "titulo": title,
        "fecha_publicacion": published,
        "expediente": expediente_match.group(1).strip() if expediente_match else None,
        "categoria": category,
        "adjuntos": docs,
        "descripcion": text,
    }


def collect_seat_pages(board_url: str, fetch: Callable[[str], tuple[str, str]], max_pages: int = 100) -> tuple[list[dict[str, Any]], int, bool]:
    """Read all linked pages in a seat-board listing; ``fetch`` returns HTML and final URL."""
    pending = [board_url]
    seen: set[str] = set()
    by_id: dict[str, dict[str, Any]] = {}
    truncated = False
    while pending:
        url = pending.pop(0)
        if url in seen:
            truncated = True
            continue
        if len(seen) >= max_pages:
            truncated = True
            break
        seen.add(url)
        try:
            page, final_url = fetch(url)
        except (OSError, requests.RequestException, ValueError):
            truncated = True
            break
        records, next_urls = parse_seat_board(page, final_url)
        for record in records:
            by_id.setdefault(record["id"], record)
        for next_url in next_urls:
            if next_url in seen:
                truncated = True
            elif len(seen) + len(pending) >= max_pages:
                truncated = True
            else:
                pending.append(next_url)
    return list(by_id.values()), len(seen), truncated


def _is_challenge(page: str) -> bool:
    low = page.casefold()
    return "what code is in the image" in low or "visitante humano" in low or "support id" in low


class GergalAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.gergal.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        truncated = False

        def fetch_listing(url: str) -> tuple[str, str]:
            nonlocal truncated
            try:
                response = session.get(url, timeout=30)
                response.raise_for_status()
            except requests.RequestException as exc:
                truncated = True
                raise ValueError(f"No se pudo leer la página del tablón {url}: {exc}") from exc
            if _is_challenge(response.text):
                truncated = True
                raise ValueError(f"La página del tablón solicita verificación humana: {url}")
            return response.text, response.url

        # A failed later page retains rows already collected and marks the result
        # incomplete. The first page must be accessible to produce a capture.
        listing_records, listing_pages, listing_truncated = collect_seat_pages(board_url, fetch_listing)
        by_id = {record["id"]: record for record in listing_records}
        truncated = truncated or listing_truncated
        if not by_id:
            raise RuntimeError(f"El tablón oficial de Gérgal no devolvió avisos accesibles: {board_url}")

        # Detail pages expose the source PDF and its own creation timestamp.
        for record in by_id.values():
            try:
                response = session.get(record["url"], timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                continue
            if _is_challenge(response.text):
                truncated = True
                continue
            detail = BeautifulSoup(response.text, "html.parser")
            fields = {}
            for item in detail.select(".c-definition-item-wrapper-inline"):
                label, value = item.select_one("dt"), item.select_one("dd")
                if label and value:
                    fields[label.get_text(" ", strip=True).casefold()] = value.get_text(" ", strip=True)
            if fields.get("fecha de creación"):
                record["fecha_creacion"] = _creation_date(fields["fecha de creación"])
            if fields.get("código csv"):
                record["csv"] = fields["código csv"]
            if fields.get("tipo de documento"):
                record["tipo_documento"] = fields["tipo de documento"]
            if fields.get("formato"):
                record["formato"] = fields["formato"]
            attachments = list(record.get("adjuntos") or [])
            frame = detail.select_one("iframe[src*='/preview/pdf/']")
            if frame:
                attachments.append({"titulo": frame.get("title") or record["titulo"], "url": urljoin(response.url, frame["src"])})
            for anchor in detail.select('a[href]'):
                if anchor.get_text(" ", strip=True).casefold() == "descargar una copia":
                    attachments.append({"titulo": "Descargar una copia", "url": urljoin(response.url, anchor["href"])})
            record["adjuntos"] = list({attachment["url"]: attachment for attachment in attachments}.values())

        # The old official municipal mirror exposes all categories plus a public
        # archive. Try both as independent feeds; retain current-seat rows if the
        # mirror is temporarily protected or unavailable.
        legacy_pages = 0
        for legacy_url in LEGACY_LISTS:
            try:
                response = session.get(legacy_url, timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                continue
            legacy_pages += 1
            if _is_challenge(response.text):
                truncated = True
                continue
            page_soup = BeautifulSoup(response.text, "html.parser")
            detail_urls = list(dict.fromkeys(
                urljoin(response.url, anchor["href"])
                for anchor in page_soup.select("a[href]")
                if _LEGACY_DETAIL.search(anchor["href"])
            ))
            # Some CMS list pages link a single expanded category result; follow
            # all municipal detail links found, while keeping the crawl bounded.
            if len(detail_urls) > 500:
                detail_urls = detail_urls[:500]
                truncated = True
            for detail_url in detail_urls:
                try:
                    detail_response = session.get(detail_url, timeout=30)
                    detail_response.raise_for_status()
                except requests.RequestException:
                    truncated = True
                    continue
                if _is_challenge(detail_response.text):
                    truncated = True
                    continue
                record = parse_legacy_detail(detail_response.text, detail_response.url)
                if record:
                    if not any(_dedup_key(record) == _dedup_key(existing) for existing in by_id.values()):
                        by_id.setdefault(record["id"], record)
        # Challenge responses are not empty boards. Their loss is reflected in
        # BoardResult.truncated so prior captures are preserved by the pipeline.
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, listing_pages - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un inventario fiable de planeamiento separado del tablón de anuncios; los instrumentos publicados aparecen como anuncios sueltos, sin feed de proyectos completo."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
