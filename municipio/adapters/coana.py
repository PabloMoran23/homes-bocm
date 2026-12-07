"""Read Coaña's current Sedipualb@ notice board and its official legacy archive."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

CURRENT_BOARD = "https://coana.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx"
LEGACY_BOARD = "https://coana.sede.e-ayuntamiento.es/action/infopublica?method=enter"
PLANNING_PAGE = "https://ayuntamientodecoana.com/ordenanzas-municipales/"
CURRENT_PLAN = "https://www.asturias.es/bopa/2011/05/12/2011-08908.pdf"
CURRENT_HOST = "coana.sedelectronica.e-ayuntamiento.es"
LEGACY_HOST = "coana.sede.e-ayuntamiento.es"
MAX_LIST_PAGES = 100
MAX_NOTICES = 5000
DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
RANGE = re.compile(r"(\d{1,2}/\d{1,2}/\d{4})(?:\s*[-–]\s*(\d{1,2}/\d{1,2}/\d{4}))?")
JSID = re.compile(r";jsessionid=[^?/#;]+", re.I)


def _clean(value: str) -> str:
    return " ".join(unescape(value or "").split())


def _iso(value: str | None) -> str | None:
    match = DATE.match(_clean(value or ""))
    if not match:
        return None
    try:
        return datetime(int(match[3]), int(match[2]), int(match[1])).date().isoformat()
    except ValueError:
        return None


def _canonical(url: str) -> str:
    parsed = urlparse(url)
    return urlunparse(parsed._replace(path=JSID.sub("", parsed.path), fragment=""))


def _stable_id(source: str, document: str) -> str:
    return f"coana-{source}-{document}"


def _next_page(soup: BeautifulSoup, page_url: str, host: str) -> str | None:
    candidates = []
    for anchor in soup.select("a[href]"):
        href = anchor.get("href", "").strip()
        text = _clean(anchor.get_text(" ", strip=True)).casefold()
        rel = " ".join(anchor.get("rel", [])).casefold()
        if not href or href.startswith(("#", "javascript:")):
            continue
        target = urljoin(page_url, href)
        if urlparse(target).hostname != host:
            continue
        if "next" in rel or text in {"siguiente", "next", "›", "»", "siguiente página", "página siguiente"}:
            candidates.append(target)
    return candidates[0] if candidates else None


def _current_rows(html: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    soup = BeautifulSoup(html, "html.parser")
    records: list[dict[str, Any]] = []
    for row in soup.select("tr.clickable"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        target = _canonical(urljoin(page_url, link.get("href", "")))
        match = re.search(r"[?&]id=(\d+)", target)
        if not match:
            continue
        image = row.select_one("img[alt]")
        title = _clean(image.get("alt", "")) if image else _clean(row.get_text(" ", strip=True))
        date_text = _clean((row.select_one("span[id*='_lblFecha']") or row).get_text(" ", strip=True))
        dates = RANGE.search(date_text)
        rec: dict[str, Any] = {
            "id": _stable_id("current", match.group(1)),
            "fuente": "sedipualba_coana",
            "sede": CURRENT_HOST,
            "documento_id": match.group(1),
            "url": target,
            "titulo": title,
        }
        if dates:
            publication = _iso(dates.group(1))
            end = _iso(dates.group(2)) if dates.group(2) else None
            if publication:
                rec["fecha_publicacion"] = publication
            if end:
                rec["fecha_fin"] = end
        records.append(rec)
    return records, _next_page(soup, page_url, CURRENT_HOST)


def _legacy_rows(html: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
    soup = BeautifulSoup(html, "html.parser")
    records: list[dict[str, Any]] = []
    for row in soup.select("table.listaPublicaciones tr"):
        description = row.select_one("td.listaPublicacionesDescripcion")
        if not description:
            continue
        link = row.select_one('a[href*="infopublica_ver.action"]')
        if not link:
            continue
        target = _canonical(urljoin(page_url, link.get("href", "")))
        match = re.search(r"[?&]id=(\d+)", target)
        if not match:
            continue
        title = _clean(description.get_text(" ", strip=True))
        publication = row.select_one("td.listaPublicacionesFechaPublicacion")
        end = row.select_one("td.listaPublicacionesFechaFin")
        rec: dict[str, Any] = {
            "id": _stable_id("legacy", match.group(1)),
            "fuente": "sedipualba_coana_archivo",
            "sede": LEGACY_HOST,
            "documento_id": match.group(1),
            "url": target,
            "titulo": title,
        }
        if publication:
            date = _iso(publication.get_text(" ", strip=True))
            if date:
                rec["fecha_publicacion"] = date
        if end:
            date = _iso(end.get_text(" ", strip=True))
            if date:
                rec["fecha_fin"] = date
        records.append(rec)
    return records, _next_page(soup, page_url, LEGACY_HOST)


def _details(html: str, base_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    result: dict[str, Any] = {}
    text = _clean(soup.get_text(" ", strip=True))
    exposed = re.search(r"Expuesto actualmente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if exposed:
        result["fecha_publicacion"] = _iso(exposed.group(1))
    # Legacy detail pages use a labeled table; labels and values are kept only
    # when the source explicitly names them.
    for row in soup.select("tr"):
        cells = [_clean(cell.get_text(" ", strip=True)) for cell in row.select("th,td")]
        if len(cells) >= 2:
            label, value = cells[0].rstrip(":"), cells[1]
            key = {"Título": "titulo", "Descripcion": "descripcion", "Descripción": "descripcion",
                   "Procedimiento": "procedimiento", "Categoría": "categoria", "Categoria": "categoria",
                   "Fecha Publicación": "fecha_publicacion", "Fecha Prevista Fin de la Publicación": "fecha_fin"}.get(label)
            if key and value:
                parsed = _iso(value) if key in {"fecha_publicacion", "fecha_fin"} else value
                if parsed:
                    result[key] = parsed
    attachments = []
    for link in soup.select('a[href]'):
        href = link.get("href", "")
        label = _clean(link.get_text(" ", strip=True))
        if "descargar.action" in href.lower() or "documento" in href.lower():
            attachments.append({"titulo": label or "Documento", "url": _canonical(urljoin(base_url, href))})
    if attachments:
        # Preserve every attachment link, including multiple files with the same label.
        result["adjuntos"] = list({item["url"]: item for item in attachments}.values())
    seal = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2}:\d{2})", text, re.I)
    if seal:
        result["sello_publicacion"] = f"{_iso(seal.group(1))}T{seal.group(2)}"
    code = re.search(r"Código de anuncio:\s*(\d+)", text, re.I)
    if code:
        result["documento_id"] = code.group(1)
    return result


class CoanaAyuntamientoAdapter(AyuntamientoAdapter):
    """Union of all current notices and notices in Coaña's former official board."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://coana.sedelectronica.e-ayuntamiento.es/")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": (config or {}).get("user_agent", "homes-municipio-coana/1.0")})

    @staticmethod
    def parse_current(html: str, page_url: str = CURRENT_BOARD):
        return _current_rows(html, page_url)

    @staticmethod
    def parse_legacy(html: str, page_url: str = LEGACY_BOARD):
        return _legacy_rows(html, page_url)

    def _fetch(self, url: str) -> str:
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        return response.text

    def _list(self, start: str, parser: Callable[[str, str], tuple[list[dict[str, Any]], str | None]], host: str,
              evidence_dir: Path | None = None, name: str = "") -> tuple[list[dict[str, Any]], int, bool]:
        output: dict[str, dict[str, Any]] = {}
        seen: set[str] = set()
        url = start
        pages = 0
        truncated = False
        delay = float(self.config.get("request_delay_s", 0.1))
        while url:
            if url in seen or pages >= MAX_LIST_PAGES:
                truncated = True
                break
            if urlparse(url).hostname != host:
                truncated = True
                break
            seen.add(url)
            if pages:
                time.sleep(delay)
            try:
                html = self._fetch(url)
            except Exception:
                truncated = True
                break
            pages += 1
            if evidence_dir:
                evidence_dir.mkdir(parents=True, exist_ok=True)
                (evidence_dir / f"{name}-list-page-{pages}.html").write_text(html, encoding="utf-8")
            rows, next_url = parser(html, url)
            if pages == 1 and not rows:
                raise ValueError(f"Public notice list yielded no records at {url}")
            for row in rows:
                output.setdefault(row["id"], row)
            if len(output) >= MAX_NOTICES:
                truncated = bool(next_url)
                break
            url = next_url
        return list(output.values()), pages, truncated

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != CURRENT_HOST:
            raise ValueError(f"Unexpected Coaña board URL: {board_url}")
        evidence_dir = Path(self.config.get("evidence_dir", "")) if self.config.get("evidence_dir") else None
        if evidence_dir and not str(evidence_dir):
            evidence_dir = None
        current, current_pages, truncated_current = self._list(
            board_url, _current_rows, CURRENT_HOST, evidence_dir, "coana-current")
        legacy, legacy_pages, truncated_legacy = self._list(
            LEGACY_BOARD, _legacy_rows, LEGACY_HOST, evidence_dir, "coana-legacy")
        records: dict[str, dict[str, Any]] = {row["id"]: row for row in [*current, *legacy]}
        delay = float(self.config.get("request_delay_s", 0.1))
        failed_details = False
        for index, rec in enumerate(records.values()):
            if index:
                time.sleep(delay)
            try:
                details = _details(self._fetch(rec["url"]), rec["url"])
                # Board listing is authoritative for title and dates; use detail
                # metadata for missing values and document-specific fields.
                for key, value in details.items():
                    if key == "adjuntos" or not rec.get(key):
                        rec[key] = value
            except Exception:
                failed_details = True
        truncated = truncated_current or truncated_legacy or failed_details
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=max(0, current_pages - 1) + max(0, legacy_pages - 1),
            truncated=truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # The municipality's current ordinances inventory names the vigente
        # Normas Subsidiarias and links their official BOPA publication.
        row = {
            "id": "coana-plan-normas-subsidiarias-2011-08908",
            "municipio": "Coaña",
            "codigo_ine": "33018",
            "titulo": "Revisión de las Normas Subsidiarias de Planeamiento del Concejo de Coaña",
            "tipo": "Normas Subsidiarias",
            "fase": "aprobación definitiva",
            "fecha": None,
            "fecha_publicacion": "2011-05-12",
            "fecha_acuerdo": "2003-05-08",
            "url": PLANNING_PAGE,
            "url_documento": CURRENT_PLAN,
            "source": "ayuntamiento",
            "origen": "normativa_urbanistica_vigente",
            "publication_ready": False,
            "geometry_status": "No se publica geometría como parte del inventario municipal.",
        }
        return {**self._write(out_jsonl, [row]), "source": PLANNING_PAGE}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
