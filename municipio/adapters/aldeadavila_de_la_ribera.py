"""Aldeadávila de la Ribera: official notice boards and SiuCyL planning feed."""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

MUNICIPAL_MIRROR = (
    "https://www.lasalina.es/Aplicaciones/GestorInter.jsp?codmun=14&funcion=lstAnuncios"
    "&prestacion=anunciosayuntamientos"
)
PLANNING_URL = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?"
    "bInfoPublica=N&provincia=37&municipio=014"
)
USER_AGENT = "homes-municipio-aldeadavila/1.0"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_DOC_ID = re.compile(r"cDocId=(\d+)")
_BOLETIN_ID = re.compile(r"doGoBoletin\('([^']+)',\s*'([^']+)'")


def _iso(value: str) -> str | None:
    match = _DMY.fullmatch(value.strip())
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


class _DiputacionRows(HTMLParser):
    """Read records only from the dedicated municipality-announcements section."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: list[str] = []
        self.links: list[tuple[str, str]] = []
        self.in_link = False
        self.href = ""
        self.link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.in_link = True
            self.href = dict(attrs).get("href") or ""
            self.link_text = []

    def handle_data(self, data: str) -> None:
        self.text.append(data)
        if self.in_link:
            self.link_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.in_link:
            label = " ".join(" ".join(self.link_text).split())
            self.links.append((self.href, label))
            self.in_link = False


def parse_municipal_mirror(page: str, source_url: str = MUNICIPAL_MIRROR) -> list[dict[str, Any]]:
    """Parse the Diputación municipality-only mirror, rejecting unknown markup."""
    decoded = html.unescape(page)
    normalized = " ".join(re.sub(r"<[^>]+>", " ", decoded).split())
    if re.search(r"No se dispone de anuncios para este municipio", normalized, re.I):
        return []
    heading = re.search(r"<h4[^>]*>\s*Anuncios del municipio\s*</h4>", decoded, re.I)
    if not heading:
        raise ValueError("La respuesta de Diputación no es el listado dedicado de anuncios municipales")
    section = decoded[heading.end():]
    municipality_home = re.search(r"<a\b[^>]*>\s*P(?:á|&aacute;|&#225;|&#xE1;)gina Web Oficial del Municipio", section, re.I)
    if municipality_home:
        section = section[:municipality_home.start()]
    parser = _DiputacionRows()
    parser.feed(section)
    rows = []
    for href, label in parser.links:
        if not label or not href or href.startswith("#") or "aldeadavila.es" in href:
            continue
        if "lasalina.es" not in href and not href.startswith("/"):
            continue
        url = urljoin(source_url, href)
        stable_key = url + "|" + label
        rows.append({
            "id": "dip-salamanca-37014-" + hashlib.sha256(stable_key.encode()).hexdigest()[:20],
            "fuente": "diputacion_salamanca_municipal",
            "url_fuente": source_url,
            "url": url,
            "titulo": label,
        })
    if rows:
        return rows
    raise ValueError("El listado dedicado de Diputación cambió y no se pudieron extraer sus anuncios")


class _PlanningParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, Any]] = []
        self.in_row = False
        self.cells: list[dict[str, Any]] = []
        self.cell: dict[str, Any] | None = None
        self.in_cell = False
        self.in_span = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        if tag == "tr":
            self.in_row, self.cells = True, []
        elif tag in ("td", "th") and self.in_row:
            self.cell = {"text": [], "links": [], "onclick": ""}
            self.cells.append(self.cell)
            self.in_cell = True
        elif tag == "a" and self.in_cell and self.cell is not None:
            href = attr.get("href") or ""
            onclick = attr.get("onclick") or ""
            title = attr.get("title") or ""
            self.cell["links"].append((href, onclick, title))
        elif tag == "span" and self.in_cell:
            self.in_span = True

    def handle_data(self, data: str) -> None:
        if self.in_cell and self.cell is not None:
            self.cell["text"].append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "span":
            self.in_span = False
        elif tag in ("td", "th"):
            self.in_cell, self.cell = False, None
        elif tag == "tr" and self.in_row:
            self.in_row = False
            self.rows.append({
                "cells": [" ".join(cell["text"]).strip() for cell in self.cells],
                "links": [link for cell in self.cells for link in cell["links"]],
            })


def parse_planning(page: str) -> list[dict[str, Any]]:
    """Parse official Junta municipal instrument rows; dates are source dates."""
    if "C\u00f3digo INE:" not in html.unescape(page) or "37014" not in html.unescape(page):
        raise ValueError("La respuesta SiuCyL no identifica el municipio 37014")
    parser = _PlanningParser()
    parser.feed(page)
    records: dict[str, dict[str, Any]] = {}
    for row in parser.rows:
        cells = row["cells"]
        if len(cells) < 5 or not cells[0] in {"PU", "OT", "GU", "UE", "CU", "EU", "SU"}:
            continue
        title = cells[4]
        if not title:
            continue
        doc_id = None
        boletin = None
        for href, onclick, _title in row["links"]:
            match = _DOC_ID.search(href)
            if match:
                doc_id = match.group(1)
            match = _BOLETIN_ID.search(onclick)
            if match:
                boletin = match.group(2)
        if not doc_id and not boletin:
            continue
        identity = doc_id or boletin or title
        document_url = urljoin("https://servicios.jcyl.es", next(
            (href for href, _onclick, _title in row["links"] if _DOC_ID.search(href)), ""
        )) or PLANNING_URL
        document_url = re.sub(r";jsessionid=[^/?]+", "", document_url, flags=re.I)
        records.setdefault(identity, {
            "id": "siucyl-37014-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "municipio": "Aldeadávila de la Ribera",
            "codigo_ine": "37014",
            "titulo": title,
            "tipo": cells[1],
            "fecha_publicacion": _iso(cells[2]),
            "fecha_acuerdo": _iso(cells[3]),
            "url": PLANNING_URL,
            "url_documento": document_url,
            "source": "siucyl",
            "origen": "planeamiento_municipal",
            "municipio_doc_id": doc_id,
            "boletin_ref": boletin,
            "lat": None,
            "lon": None,
            "geometry": None,
        })
    if not records:
        raise ValueError("SiuCyL no expuso filas verificables para el municipio")
    return list(records.values())


class AldeadavilaDeLaRiberaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = "") -> None:
        super().__init__(slug, config, base_url or "https://aldeadavila.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union of the full Gestiona board and Diputación's dedicated mirror."""
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        rows: dict[str, dict[str, Any]] = {}
        urls: set[str] = set()
        for row in board.anuncios:
            row = {**row, "url_fuente": board_url}
            rows[row["id"]] = row
            urls.add(str(row.get("url") or "").rstrip("/").lower())
        truncated = board.truncated
        clicks = board.clicks
        try:
            request = Request(MUNICIPAL_MIRROR, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
            with urlopen(request, timeout=30) as response:
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("mirror response exceeds 2 MB")
            mirrored = parse_municipal_mirror(raw.decode("latin-1"))
            for row in mirrored:
                normalized_url = str(row.get("url") or "").rstrip("/").lower()
                if normalized_url and normalized_url in urls:
                    continue
                rows.setdefault(row["id"], row)
                if normalized_url:
                    urls.add(normalized_url)
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    def _planning_records(self) -> list[dict[str, Any]]:
        request = Request(PLANNING_URL, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=45) as response:
            raw = response.read(5_000_001)
        if len(raw) > 5_000_000:
            raise ValueError("SiuCyL response exceeds 5 MB")
        return parse_planning(raw.decode("utf-8"))

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning_records()
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
