"""Read Riópar's public Sedipualba notice board and RSS feed."""
from __future__ import annotations

import hashlib
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://riopar.sedipualba.es/tablondeanuncios/default.aspx"
RSS_URL = "https://riopar.sedipualba.es/tablondeanuncios/tablon_rss.aspx"
_USER_AGENT = "homes-municipio-riopar/1.0"
_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def _date(value: str) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    try:
        d, m, y = (int(x) for x in match.groups())
        return datetime(y, m, d).date().isoformat()
    except ValueError:
        return None


def _fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read().decode(response.headers.get_content_charset() or "utf-8", errors="replace")


def _record(url: str, title: str, dates: str = "", description: str = "", attachments=None) -> dict[str, Any]:
    parsed = urlparse(url)
    code = re.search(r"[?&]id=(\d+)", url)
    source_id = code.group(1) if code else hashlib.sha256((url + title).encode()).hexdigest()[:20]
    published, expiry = (_date(part) for part in dates.split("-", 1)) if dates else (None, None)
    return {
        "id": f"sedipualba-riopar-{source_id}", "fuente": "sedipualba-riopar",
        "sede": parsed.netloc, "documento_id": source_id, "url": url,
        "titulo": title, "fecha_publicacion": published, "fecha_fin": expiry,
        "descripcion": description or None,
        "adjuntos": attachments or [],
    }


def parse_board_page(page: str, base_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], str | None]:
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for link in soup.select('a[href*="anuncio.aspx?id="]'):
        href = urljoin(base_url, link.get("href", ""))
        if urlparse(href).hostname != urlparse(BOARD_URL).hostname:
            continue
        row = link.find_parent("tr")
        if row is None:
            continue
        cells = row.find_all("td", recursive=False)
        title = " ".join(cells[-1].stripped_strings) if cells else link.get("title", "").strip()
        if not title:
            title = link.get("title", "").strip()
        dates = " ".join(cells[1].stripped_strings) if len(cells) > 1 else ""
        if title:
            rows.append(_record(href, title, dates))
    next_url = None
    for a in soup.select("a[href]"):
        label = " ".join(a.stripped_strings).strip().lower()
        if label in {"siguiente", "next", "›", ">"} and a.get("href") not in {None, "", "#"}:
            next_url = urljoin(base_url, a["href"])
            break
    return rows, next_url


def parse_rss(xml_text: str) -> list[dict[str, Any]]:
    root = ET.fromstring(xml_text)
    records = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        description = BeautifulSoup(item.findtext("description") or "", "html.parser").get_text(" ", strip=True)
        if title and link and urlparse(link).hostname == urlparse(BOARD_URL).hostname:
            records.append(_record(link, title, description=description))
    return records


class RioparAyuntamientoAdapter(AyuntamientoAdapter):
    """Anuncios Sedipualba; Riópar no tiene una verificada planificación activa."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        base = board_url
        # First page, all exposed pages, and the official RSS mirror are unioned.
        records: dict[str, dict[str, Any]] = {}
        next_url: str | None = base
        seen_pages: set[str] = set()
        truncated = False
        pages = 0
        while next_url:
            if next_url in seen_pages or pages >= 100:
                truncated = True
                break
            seen_pages.add(next_url)
            pages += 1
            try:
                page_records, next_page = parse_board_page(_fetch(next_url), base)
            except Exception:
                if pages == 1:
                    raise
                truncated = True
                break
            for record in page_records:
                records.setdefault(record["id"], record)
            next_url = next_page
            if next_url and urlparse(next_url).hostname != urlparse(base).hostname:
                truncated = True
                break
            if next_url:
                time.sleep(0.1)
        rss_url = urljoin(base, "tablon_rss.aspx")
        try:
            for record in parse_rss(_fetch(rss_url)):
                records.setdefault(record["id"], record)
        except Exception:
            truncated = True
        # Fetch detail pages to capture explicit notice body and document links.
        for record in records.values():
            try:
                soup = BeautifulSoup(_fetch(record["url"]), "html.parser")
                text = soup.get_text(" ", strip=True)
                match = re.search(r"Expuesto actualmente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
                if match and not record.get("fecha_publicacion"):
                    record["fecha_publicacion"] = _date(match.group(1))
                record["descripcion"] = text[:4000] or record.get("descripcion")
                record["adjuntos"] = [
                    {"titulo": a.get_text(" ", strip=True), "url": urljoin(record["url"], a["href"])}
                    for a in soup.select('a[href*="documento.aspx"]')
                ]
                record["expediente"] = re.search(r"Código de anuncio:\s*(\d+)", text).group(1) if re.search(r"Código de anuncio:\s*(\d+)", text) else None
            except Exception:
                truncated = True
        return BoardResult(board_url=base, anuncios=list(records.values()), clicks=max(0, pages - 1), truncated=truncated)
