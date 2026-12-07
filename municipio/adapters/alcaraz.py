"""Read Alcaraz's public Sedipualba municipal notice board and archive."""
from __future__ import annotations

import hashlib
import re
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://alcaraz.sedipualba.es/tablondeanuncios/"
ARCHIVE = BOARD + "default.aspx?pub=false"
RSS = BOARD + "tablon_rss.aspx"


def _iso(value: str) -> str | None:
    match = re.search(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)", value)
    if not match:
        return None
    try:
        return datetime(*(int(v) for v in (match.group(3), match.group(2), match.group(1)))).date().isoformat()
    except ValueError:
        return None


def _record(title: str, url: str, publish: str | None = None, expiry: str | None = None,
            details: dict[str, Any] | None = None) -> dict[str, Any]:
    parsed = urlparse(url)
    match = re.search(r"(?:\?|&)id=(\d+)", url, re.I)
    identity = match.group(1) if match else hashlib.sha256(url.encode()).hexdigest()[:20]
    return {"id": f"sedipualba-alcaraz-{identity}", "fuente": "sedipualba", "sede": parsed.netloc,
            "documento_id": identity, "url": url, "titulo": title,
            "fecha_publicacion": publish, "fecha_fin": expiry, **(details or {})}


def parse_archive(page: str, page_url: str = ARCHIVE) -> tuple[list[dict[str, Any]], str | None]:
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for table_row in soup.select("table tr"):
        link = table_row.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        cells = [c.get_text(" ", strip=True) for c in table_row.select("th,td")]
        title = link.get_text(" ", strip=True)
        # The source archive presents an explicit publication/exposure range.
        span = re.search(r"(\d{1,2}/\d{1,2}/\d{4})\s*(?:-|–|a)\s*(\d{1,2}/\d{1,2}/\d{4})", " ".join(cells))
        if not title:
            title = next((cell for cell in cells if cell and not re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}(?:\s*[-–a]\s*\d{1,2}/\d{1,2}/\d{4})?", cell)), "")
        target = urljoin(page_url, link["href"])
        if urlparse(target).netloc != "alcaraz.sedipualba.es":
            continue
        rows.append(_record(title, target, _iso(span.group(1)) if span else None,
                            _iso(span.group(2)) if span else None,
                            {"descripcion": title, "categoria": None, "procedimiento": None,
                             "celdas": cells[1:]}))
    next_url = None
    for link in soup.select("a[href]"):
        label = link.get_text(" ", strip=True).lower()
        if label in {"siguiente", "next", "›", "»", "siguiente »"}:
            candidate = urljoin(page_url, link["href"])
            if urlparse(candidate).netloc == "alcaraz.sedipualba.es":
                next_url = candidate
                break
    return rows, next_url


def parse_rss(xml: str) -> list[dict[str, Any]]:
    root = ET.fromstring(xml)
    rows = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        if not title or not url or urlparse(url).netloc != "alcaraz.sedipualba.es":
            continue
        published = None
        raw_date = item.findtext("pubDate")
        if raw_date:
            try:
                published = datetime.strptime(raw_date.strip(), "%a, %d %b %Y %H:%M:%S %Z").date().isoformat()
            except ValueError:
                pass
        rows.append(_record(title, url, published, details={"descripcion": title}))
    return rows


def parse_detail(page: str, detail_url: str) -> list[dict[str, str]]:
    """Return the official document links exposed on an announcement detail page."""
    soup = BeautifulSoup(page, "html.parser")
    docs = {}
    for link in soup.select('a[href*="/tablondeanuncios/documento.aspx"]'):
        target = urljoin(detail_url, link["href"])
        if urlparse(target).netloc == "alcaraz.sedipualba.es":
            docs.setdefault(target, {"titulo": link.get_text(" ", strip=True) or "Documento adjunto", "url": target})
    return list(docs.values())


class AlcarazAyuntamientoAdapter(AyuntamientoAdapter):
    """All notices from the live board, the published archive, and its RSS feed."""
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-alcaraz/1.0"}
        records: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        truncated = False
        try:
            # The live board establishes public access/session; archive exposes the published notices.
            response = session.get(board_url, timeout=30, headers=headers)
            response.raise_for_status()
            if urlparse(response.url).netloc != "alcaraz.sedipualba.es" or "<html" not in response.text.lower():
                raise ValueError("La respuesta no es una página pública del tablón de Sedipualba")
            pending = [ARCHIVE]
            while pending:
                page_url = pending.pop(0)
                if page_url in visited:
                    truncated = True
                    break
                visited.add(page_url)
                page = session.get(page_url, timeout=30, headers=headers)
                page.raise_for_status()
                parsed, next_url = parse_archive(page.text, page.url)
                for row in parsed:
                    records.setdefault(row["id"], row)
                if next_url:
                    if next_url in visited:
                        truncated = True
                        break
                    pending.append(next_url)
                if len(visited) >= 100 and pending:
                    truncated = True
                    break
            rss = session.get(RSS, timeout=30, headers=headers)
            rss.raise_for_status()
            for row in parse_rss(rss.text):
                records.setdefault(row["id"], row)
            for record in records.values():
                try:
                    detail = session.get(record["url"], timeout=30, headers=headers)
                    detail.raise_for_status()
                    record["adjuntos"] = parse_detail(detail.text, detail.url)
                except requests.RequestException:
                    record["adjuntos"] = []
                    truncated = True
        except Exception as exc:
            if records:
                truncated = True
            else:
                raise
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, len(visited) - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un inventario oficial y actualizado de expedientes de planeamiento; la documentación disponible solo identifica las NNSS vigentes."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público oficial de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
