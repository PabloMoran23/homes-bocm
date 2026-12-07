"""Lectores de anuncios de los tablones oficiales de Torremejía."""
from __future__ import annotations

import re
import time
from datetime import date
from typing import Any, Callable
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


TABLON = "https://torremejia.es/tablon.php"
USER_AGENT = "homes-municipio-torremejia/1.0 (public read-only municipal capture)"
MAX_PAGES = 100


def _iso_dmy(value: str | None) -> str | None:
    match = re.search(r"(?<!\d)(\d{1,2})-(\d{1,2})-(\d{4})(?!\d)", value or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def parse_tablon_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse all notice cards and every archive page exposed by the paginator."""
    soup = BeautifulSoup(page, "html.parser")
    if soup.select_one(".link-list") is None:
        raise ValueError(f"Torremejía notice board page has no notice list: {page_url}")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select(".link-list a.abrirModal[href]"):
        target = urljoin(page_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.hostname != "torremejia.es" or not re.fullmatch(r"/ver\.php", parsed.path):
            continue
        params = dict(part.split("=", 1) for part in parsed.query.split("&") if "=" in part)
        document_id = params.get("pag")
        if not document_id or not document_id.isdigit():
            continue
        date_text = anchor.select_one("span.opacity-25")
        published = _iso_dmy(date_text.get_text(" ", strip=True) if date_text else anchor.get("title"))
        title_span = anchor.select_one("span[style]")
        title = title_span.get_text(" ", strip=True) if title_span else anchor.get("title", "")
        title = re.sub(r"\s*\uF08E\s*$", "", title).strip()
        if not title:
            continue
        row_id = "torremejia-dip-tablon-" + document_id
        rows.setdefault(row_id, {
            "id": row_id,
            "fuente": "tablon_diputacion",
            "sede": "torremejia.es (servicio de Diputación de Badajoz)",
            "documento_id": document_id,
            "titulo": title,
            "url": target,
            "url_publicacion": target,
            "fecha_publicacion": published,
        })

    page_urls = []
    last_ini = None
    for anchor in soup.select("a[href]"):
        label = anchor.get_text(" ", strip=True)
        if label.casefold().startswith("última"):
            query = parse_qs(urlparse(urljoin(page_url, anchor["href"])).query)
            try:
                last_ini = int(query.get("ini", [""])[0])
            except ValueError:
                pass
    for anchor in soup.select("a[href]"):
        target = urljoin(page_url, anchor["href"])
        parsed_target = urlparse(target)
        query = parse_qs(parsed_target.query)
        label = anchor.get_text(" ", strip=True)
        ini_values = query.get("ini", [])
        if (parsed_target.hostname == "torremejia.es" and parsed_target.path == "/tablon.php"
                and ini_values and (label.isdigit() or label.casefold().startswith("última")
                                    or label.casefold() == "siguientes")):
            try:
                if last_ini is None or int(ini_values[0]) <= last_ini:
                    page_urls.append(target)
            except ValueError:
                continue
    return list(rows.values()), list(dict.fromkeys(page_urls))


def parse_detail(page: str, detail_url: str) -> dict[str, Any]:
    """Extract source-provided description and linked publication documents."""
    soup = BeautifulSoup(page, "html.parser")
    card = soup.select_one(".containerpopup")
    if card is None:
        raise ValueError(f"Torremejía notice detail has no content card: {detail_url}")
    result: dict[str, Any] = {}
    description = card.select_one(".descr")
    if description:
        value = description.get_text(" ", strip=True)
        if value:
            result["descripcion"] = value
    attachments = []
    for anchor in card.select("a[href]"):
        target = urljoin(detail_url, anchor["href"])
        parsed = urlparse(target)
        if parsed.hostname != "torremejia.es" or "/documentos/" not in parsed.path:
            continue
        parent = anchor.parent
        doc_description = None
        doc_date = None
        if parent:
            for span in parent.select("span"):
                text = span.get_text(" ", strip=True)
                if re.search(r"Descripción\s*:", text, re.I):
                    doc_description = re.sub(r"^.*?Descripción\s*:\s*", "", text, flags=re.I).strip() or None
                if re.search(r"Fecha de Alta\s*:", text, re.I):
                    raw_date = re.sub(r"^.*?Fecha de Alta\s*:\s*", "", text, flags=re.I)
                    doc_date = _iso_dmy(raw_date.replace("/", "-"))
        attachment = {"titulo": anchor.get_text(" ", strip=True), "url": target}
        if doc_description:
            attachment["descripcion"] = doc_description
        if doc_date:
            attachment["fecha_alta"] = doc_date
        attachments.append(attachment)
    if attachments:
        result["adjuntos"] = attachments
        if not result.get("descripcion"):
            descriptions = list(dict.fromkeys(a["descripcion"] for a in attachments if a.get("descripcion")))
            if descriptions:
                result["descripcion"] = "\n".join(descriptions)
    return result


def crawl_tablon(board_url: str = TABLON, *, fetch: Callable[[str], str] | None = None,
                 max_pages: int = MAX_PAGES) -> BoardResult:
    """Crawl every page exposed by the official Diputación hosted municipal board."""
    if fetch is None:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})

        def fetch(url: str) -> str:
            response = session.get(url, timeout=45)
            response.raise_for_status()
            if urlparse(response.url).hostname != "torremejia.es":
                raise ValueError(f"Unexpected Torremejía board redirect: {response.url}")
            if len(response.content) > 5_000_000:
                raise ValueError(f"Torremejía board page too large: {response.url}")
            return response.text

    pending = [board_url]
    seen_pages: set[str] = set()
    rows: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    while pending:
        page_url = pending.pop(0)
        if page_url in seen_pages:
            continue
        if pages >= max_pages:
            truncated = True
            break
        seen_pages.add(page_url)
        if pages:
            time.sleep(0.5)
        try:
            page_rows, page_urls = parse_tablon_page(fetch(page_url), page_url)
        except Exception:
            truncated = True
            break
        pages += 1
        if not page_rows:
            truncated = True
        for row in page_rows:
            rows.setdefault(row["id"], row)
        pending.extend(url for url in page_urls if url not in seen_pages and url not in pending)
    return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages - 1), truncated=truncated)


def enrich_details(rows: list[dict[str, Any]], *, fetch: Callable[[str], str] | None = None) -> bool:
    """Read public notice detail pages for descriptions and available attachments."""
    if fetch is None:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})

        def fetch(url: str) -> str:
            response = session.get(url, timeout=45)
            response.raise_for_status()
            if urlparse(response.url).hostname != "torremejia.es":
                raise ValueError(f"Unexpected Torremejía notice redirect: {response.url}")
            if len(response.content) > 5_000_000:
                raise ValueError(f"Torremejía notice detail too large: {response.url}")
            return response.text

    truncated = False
    for row in rows:
        try:
            details = parse_detail(fetch(row["url"]), row["url"])
            row.update(details)
        except Exception:
            truncated = True
        time.sleep(0.5)
    return truncated


class TorremejiaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://torremejia.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Return the deduplicated union of the municipal archive and Gestiona board."""
        archive = crawl_tablon(TABLON)
        details_truncated = enrich_details(archive.anuncios)
        by_id = {row["id"]: row for row in archive.anuncios}
        truncated = archive.truncated or details_truncated
        try:
            sede = read_board(board_url, delay_s=0)
            for row in sede.anuncios:
                by_id.setdefault(row["id"], row)
            truncated = truncated or sede.truncated
        except Exception:
            # The mirror remains useful, but a failed official source means the union
            # cannot be considered complete.
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()),
                           clicks=archive.clicks, truncated=truncated)

    @staticmethod
    def _write_empty(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl):
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
