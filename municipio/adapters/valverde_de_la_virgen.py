"""Capture the official Valverde municipal board and its paginated web archive."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://aytovalverdedelavirgen.sedelectronica.es/board/"
ARCHIVE_URL = "https://www.aytovalverdedelavirgen.es/ayuntamiento/tablon-de-anuncios/index1.html"
ARCHIVE_HOST = "www.aytovalverdedelavirgen.es"
USER_AGENT = "homes-municipio-valverde-de-la-virgen/1.0"
MAX_ARCHIVE_PAGES = 100


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    value = re.sub(r"\s+", " ", value).strip()
    for fmt in ("%B %d, %Y", "%b %d, %Y", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    # CMS date fields include a weekday and the Spanish daylight-saving zone,
    # for example: Mon Sep 22 00:00:00 CEST 2025.
    match = re.search(r"\b([A-Z][a-z]{2})\s+(\d{1,2})\s+\d{2}:\d{2}:\d{2}\s+[A-Z]{2,5}\s+(\d{4})\b", value)
    if match:
        try:
            return datetime.strptime(" ".join(match.groups()), "%b %d %Y").date().isoformat()
        except ValueError:
            pass
    return None


def _canonical(url: str) -> str:
    parsed = urlparse(url)
    return parsed._replace(query="", fragment="").geturl()


def _page_url(url: str) -> str:
    parsed = urlparse(url)
    return parsed._replace(fragment="").geturl()


def _stable_id(title: str, date: str | None, expediente: str | None = None, source_url: str = "") -> str:
    identity = "|".join((" ".join(title.casefold().split()), date or "", expediente or "", source_url))
    return "valverde-notice-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]


def parse_archive_page(page_html: str, page_url: str) -> tuple[list[dict], str | None]:
    """Parse one municipal archive page and return the discovered next page URL."""
    soup = BeautifulSoup(page_html, "html.parser")
    notices: list[dict] = []
    for heading in soup.select("h3"):
        link = heading.select_one("a[href]")
        if not link:
            continue
        title = link.get_text(" ", strip=True)
        url = _canonical(urljoin(page_url, link["href"]))
        if not title or urlparse(url).hostname != ARCHIVE_HOST or "/_contenidos/tablon-de-anuncios/" not in urlparse(url).path:
            continue
        container = heading.parent
        text = container.get_text(" ", strip=True) if container else ""
        date_match = re.search(r"Fecha de publicación:\s*(.+?)(?=\s+Bolet[ií]n:|$)", text, re.I)
        bulletin_match = re.search(r"Bolet[ií]n:\s*(.+?)(?=\s+Fecha de publicación:|$)", text, re.I)
        published = _iso_date(date_match.group(1) if date_match else None)
        bulletin = bulletin_match.group(1).strip(" .") if bulletin_match else None
        notices.append({
            "id": _stable_id(title, published, source_url=url), "fuente": "web_municipal",
            "titulo": title, "url": url, "fecha_publicacion": published,
            "boletin": bulletin,
        })

    next_url = None
    for link in soup.select("a[href]"):
        if re.search(r"siguiente", link.get_text(" ", strip=True), re.I):
            candidate = _page_url(urljoin(page_url, link["href"]))
            if urlparse(candidate).hostname == ARCHIVE_HOST and urlparse(candidate).path.startswith("/ayuntamiento/tablon-de-anuncios/"):
                next_url = candidate
            break
    return notices, next_url


def parse_archive_detail(page_html: str, record: dict, detail_url: str) -> dict:
    """Enrich an archive entry with explicit detail text and official attachments."""
    soup = BeautifulSoup(page_html, "html.parser")
    main = soup.select_one(".contenido, #contenido, article, main") or soup.body or soup
    description = main.get_text(" ", strip=True)
    attachments: dict[str, dict[str, str]] = {}
    for link in main.select("a[href]"):
        target = _canonical(urljoin(detail_url, link["href"]))
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"}:
            continue
        label = link.get_text(" ", strip=True)
        if parsed.hostname == ARCHIVE_HOST and ("/export/" in parsed.path or parsed.path.lower().endswith((".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx"))):
            attachments.setdefault(target, {"titulo": label, "url": target})
    out = dict(record)
    out["descripcion"] = description or None
    out["adjuntos"] = list(attachments.values())
    out["url"] = _canonical(detail_url)
    return out


def read_municipal_archive(
    start_url: str = ARCHIVE_URL,
    *,
    fetch: Callable[[str], str] | None = None,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Read every page and linked detail in the exposed municipal web archive."""
    if fetch is None:
        def fetch(url: str) -> str:
            response = requests.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            if urlparse(response.url).hostname != ARCHIVE_HOST:
                raise ValueError(f"Unexpected municipal archive redirect: {response.url}")
            return response.text

    rows: dict[str, dict] = {}
    visited: set[str] = set()
    current: str | None = start_url
    truncated = False
    while current:
        current = _page_url(current)
        if current in visited:
            truncated = True
            break
        if len(visited) >= max_pages:
            truncated = True
            break
        if urlparse(current).hostname != ARCHIVE_HOST:
            truncated = True
            break
        visited.add(current)
        try:
            page = fetch(current)
        except Exception:  # retain earlier pages while exposing an incomplete capture
            truncated = True
            break
        found, next_url = parse_archive_page(page, current)
        if not found and not rows:
            raise ValueError(f"Municipal archive page has no recognized notice entries: {current}")
        if not found and rows:
            truncated = True
            break
        for item in found:
            try:
                detail = fetch(item["url"])
            except Exception:
                truncated = True
            else:
                item = parse_archive_detail(detail, item, item["url"])
            rows.setdefault(item["id"], item)
        current = next_url
    return BoardResult(board_url=start_url, anuncios=list(rows.values()), clicks=max(0, len(visited) - 1), truncated=truncated)


def _merge_results(results: list[BoardResult]) -> BoardResult:
    merged: dict[str, dict] = {}
    identity_to_ids: dict[tuple[str, str | None], list[str]] = {}
    for result in results:
        for row in result.anuncios:
            row.setdefault("fuente_origen", row.get("fuente"))
            title = " ".join(str(row.get("titulo") or "").casefold().split())
            date = row.get("fecha_publicacion")
            key = (title, date)
            match_id = next((candidate for candidate in identity_to_ids.get(key, [])
                             if merged[candidate].get("fuente_origen") != row.get("fuente_origen")), None)
            if match_id:
                prior = merged[match_id]
                prior.setdefault("fuentes", [prior.get("fuente_origen")])
                if row.get("fuente_origen") not in prior["fuentes"]:
                    prior["fuentes"].append(row.get("fuente_origen"))
                prior.setdefault("urls_fuente", [prior.get("url")])
                if row.get("url") and row["url"] not in prior["urls_fuente"]:
                    prior["urls_fuente"].append(row["url"])
                for field in ("expediente", "procedimiento", "categoria", "descripcion", "adjuntos"):
                    if not prior.get(field) and row.get(field):
                        prior[field] = row[field]
                continue
            row = dict(row)
            identity_to_ids.setdefault(key, []).append(row["id"])
            merged[row["id"]] = row
    return BoardResult(
        board_url=results[0].board_url if results else BOARD_URL,
        anuncios=list(merged.values()),
        clicks=sum(result.clicks for result in results),
        truncated=any(result.truncated for result in results),
    )


class ValverdeDeLaVirgenAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        # The Gestiona board is read by the shared Wicket/session-aware reader;
        # the municipal CMS exposes a separate paginated archive and detail pages.
        results: list[BoardResult] = []
        failed_source = False
        try:
            results.append(read_board(board_url))
        except Exception:
            failed_source = True
        try:
            results.append(read_municipal_archive())
        except Exception:
            failed_source = True
        combined = _merge_results(results)
        combined.truncated = combined.truncated or failed_source
        return combined

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un feed fiable de expedientes de proyectos: PLAU es un archivo de instrumentos de planeamiento; la página municipal PGOU describe su tramitación y no ofrece un inventario de proyectos."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
