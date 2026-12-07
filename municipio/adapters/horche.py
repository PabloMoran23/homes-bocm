"""Public municipal notices and planning feed for Horche.

The announcement reader captures both the active e-sede board and the
municipality's paginated ``Anuncios, Bandos y Edictos`` archive. No topic or
date filters are applied.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://horche.sedelectronica.es/board/"
ARCHIVE_URL = "https://www.horche.org/ayuntamiento/anuncios"
PLANNING_URL = "https://www.horche.org/servicios/urbanismo/planeamiento-urbanistico"
_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_NEXT_LABEL = re.compile(r"elementos siguientes", re.I)


def _iso(value: str) -> str | None:
    match = _DMY.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _stable_id(source: str, identity: str) -> str:
    return "horche-" + hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:24]


def _clean(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def parse_board(html: str, board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse all notice rows on the official active e-sede board."""
    soup = BeautifulSoup(html, "html.parser")
    records: list[dict[str, Any]] = []
    for row in soup.select("tr"):
        title_cell = row.select_one("td.class_name")
        if not title_cell:
            continue
        link = title_cell.select_one("a[href]")
        title = _clean(link.get("title") or link.get_text(" ", strip=True)) if link else _clean(title_cell.get_text(" ", strip=True))
        if not title:
            continue
        fields = {}
        for css, key in (("class_folderCode", "expediente"), ("class_folderName", "procedimiento"),
                         ("class_boardCategory", "categoria"), ("class_description", "descripcion"),
                         ("class_dateFrom", "fecha_publicacion"), ("class_endDate", "fecha_fin")):
            cell = row.select_one(f"td.{css}")
            text = _clean(cell.get_text(" ", strip=True)) if cell else ""
            if text:
                fields[key] = _iso(text) if key in {"fecha_publicacion", "fecha_fin"} else text
        source_url = urljoin(board_url, link.get("href")) if link and link.get("href") else board_url
        doc_id = urlparse(source_url).path.rstrip("/").split("/")[-1]
        records.append({
            "id": _stable_id("sede", doc_id or f"{fields.get('expediente', '')}|{title}|{fields.get('fecha_publicacion', '')}"),
            "fuente": "sede_horche", "sede": urlparse(board_url).netloc,
            "documento_id": doc_id if doc_id != "board" else None,
            "url": source_url, "titulo": title, **fields,
            "adjuntos": [],
        })
    return records


def parse_archive_page(html: str, page_url: str = ARCHIVE_URL) -> tuple[list[dict[str, Any]], str | None]:
    """Parse one Plone listing page and return its next page URL if present."""
    soup = BeautifulSoup(html, "html.parser")
    records: list[dict[str, Any]] = []
    for row in soup.select("tr"):
        link = row.select_one("a.contenttype-announcement[href]")
        if not link:
            continue
        title = _clean(link.get_text(" ", strip=True))
        if not title:
            continue
        cells = row.find_all("td", recursive=False)
        published_text = _clean(cells[1].get_text(" ", strip=True)) if len(cells) > 1 else ""
        source_url = urljoin(page_url, link["href"])
        records.append({
            "id": _stable_id("web", source_url), "fuente": "web_municipal_horche",
            "url": source_url, "titulo": title, "fecha_publicacion": _iso(published_text),
            "adjuntos": [],
        })
    next_url = None
    current = page_url
    current_start = int(parse_qs(urlparse(current).query).get("b_start:int", ["0"])[0])
    candidates = []
    for link in soup.select("a[href]"):
        if not _NEXT_LABEL.search(_clean(link.get_text(" ", strip=True))):
            continue
        target = urljoin(page_url, link["href"])
        start = int(parse_qs(urlparse(target).query).get("b_start:int", ["0"])[0])
        if start > current_start:
            candidates.append((start, target))
    if candidates:
        next_url = min(candidates)[1]
    return records, next_url


class HorcheAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-horche/1.0")})

    def _get(self, url: str) -> str:
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        final_host = urlparse(response.url).hostname
        allowed = {"horche.sedelectronica.es", "www.horche.org", "horche.org"}
        if final_host not in allowed:
            raise ValueError(f"Unexpected source redirect: {response.url}")
        return response.text

    def _save_evidence(self, name: str, body: str) -> None:
        directory = self.config.get("evidence_dir")
        if directory:
            path = Path(directory) / "horche-source" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")

    def read_anuncios(self, board_url: str) -> BoardResult:
        board_url = board_url or self.config.get("board_url", BOARD_URL)
        archive_url = self.config.get("municipal_archive_url", ARCHIVE_URL)
        rows: dict[str, dict[str, Any]] = {}
        truncated = False
        pages = 0
        visited: set[str] = set()

        try:
            board_html = self._get(board_url)
            self._save_evidence("board.html", board_html)
            board_rows = parse_board(board_html, board_url)
            if not board_rows and not ("emptyRow" in board_html or "Sin anuncios" in board_html):
                raise ValueError("e-sede response did not confirm an empty board or contain notice rows")
            for record in board_rows:
                rows[record["id"]] = record
            pages += 1
        except Exception:
            truncated = True

        current: str | None = archive_url
        archive_pages = 0
        while current and archive_pages < 100:
            if current in visited:
                truncated = True
                break
            visited.add(current)
            try:
                body = self._get(current)
                self._save_evidence(f"archive-{archive_pages + 1:03}.html", body)
                found, next_url = parse_archive_page(body, current)
                if not found and archive_pages == 0:
                    raise ValueError("municipal announcement archive has no recognized listing")
                for record in found:
                    rows[record["id"]] = record
                archive_pages += 1
                pages += 1
                current = next_url
            except Exception:
                truncated = True
                break
        if current:
            truncated = True

        # Add public article text and document links where available. The list
        # itself remains useful when an individual article is temporarily down.
        for record in list(rows.values()):
            if record["fuente"] != "web_municipal_horche":
                continue
            try:
                detail_html = self._get(record["url"])
                self._save_evidence("detail-" + record["id"] + ".html", detail_html)
                soup = BeautifulSoup(detail_html, "html.parser")
                core = soup.select_one("#content-core")
                if core:
                    description = _clean(core.get_text(" ", strip=True))
                    if description:
                        record["descripcion"] = description
                    attachments = []
                    for anchor in core.select("a[href]"):
                        target = urljoin(record["url"], anchor["href"])
                        if urlparse(target).hostname not in {"www.horche.org", "horche.org"}:
                            continue
                        if target.rstrip("/") == record["url"].rstrip("/"):
                            continue
                        attachments.append({"titulo": _clean(anchor.get_text(" ", strip=True)), "url": target})
                    if attachments:
                        record["adjuntos"] = attachments
            except Exception:
                truncated = True

        # Merge cross-published copies by normalized title and publication date,
        # retaining their source URLs and all available metadata.
        merged: dict[tuple[str, str], dict[str, Any]] = {}
        for record in rows.values():
            key = (_clean(record.get("titulo", "")).casefold(), record.get("fecha_publicacion") or "")
            existing = merged.get(key)
            if existing is None:
                merged[key] = record
                continue
            existing.setdefault("fuentes", [existing["fuente"]])
            existing["fuentes"].append(record["fuente"])
            existing.setdefault("urls_fuente", [existing["url"]])
            existing["urls_fuente"].append(record["url"])
            for field in ("expediente", "procedimiento", "categoria", "descripcion"):
                if not existing.get(field) and record.get(field):
                    existing[field] = record[field]
            existing["adjuntos"] = list({item["url"]: item for item in existing.get("adjuntos", []) + record.get("adjuntos", [])}.values())
        return BoardResult(board_url=board_url, anuncios=list(merged.values()), clicks=pages, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        url = self.config.get("planning_url", PLANNING_URL)
        body = self._get(url)
        self._save_evidence("planning.html", body)
        soup = BeautifulSoup(body, "html.parser")
        text = _clean(soup.get_text(" ", strip=True))
        marker = "Programa de Actuación Urbanizadora de los sectores 22+23+24"
        if marker not in text:
            raise ValueError("The municipal planning page no longer exposes the verified sectors 22+23+24 PAU")
        records = [{
            "id": "horche-pau-sectores-22-23-24", "municipio": "Horche", "codigo_ine": "19143",
            "titulo": marker, "tipo": "Programa de Actuación Urbanizadora",
            "url": url, "source": "ayuntamiento", "origen": "inventario_planeamiento_municipal",
            "fecha_acuerdo": "2025-01-28", "fecha_publicacion_bop": "2025-02-21",
            "fecha_publicacion_docm": "2025-05-16", "publication_ready": False,
            "geometry_status": "unavailable",
        }]
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {"count": len(records), "written": len(records), "publication_ready": False, "coverage": "municipal_planning_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
