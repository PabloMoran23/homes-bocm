"""Public reader for Carrión de los Céspedes' official electronic notice board."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sede.carriondeloscespedes.es/tablon-1.0/do/entradaPublica?ine=41025"
MAX_PAGES = 100


def _iso(value: str) -> str | None:
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", value or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _next_page(soup: BeautifulSoup, current_url: str) -> str | None:
    for link in soup.select('a[href]'):
        label = " ".join((link.get("rel") or [])).lower() + " " + link.get_text(" ", strip=True).lower()
        if "next" in label or "siguiente" in label:
            target = urljoin(current_url, link["href"])
            if urlparse(target).hostname == urlparse(BOARD).hostname:
                return target
    return None


def parse_page(page: str, page_url: str = BOARD) -> tuple[list[dict[str, Any]], str | None]:
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.tablaGrid")
    if table is None:
        raise ValueError("La respuesta oficial no contiene la tabla de edictos")
    rows = []
    host = urlparse(BOARD).netloc
    for tr in table.select("tr.odd, tr.even"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 11:
            continue
        entity, reference, procedure, attachment = [c.get_text(" ", strip=True) for c in cells[:4]]
        title = cells[5].get_text(" ", strip=True)
        origin = cells[6].get_text(" ", strip=True)
        published = cells[7].get_text(" ", strip=True)
        permanent = cells[9].get_text(" ", strip=True)
        expires = cells[10].get_text(" ", strip=True)
        if not title or entity != "41025":
            continue
        attachment_url = urljoin(page_url, attachment)
        permanent_url = urljoin("https://sede.carriondeloscespedes.es/", permanent) if permanent else None
        identity = f"{host}|{entity}|{reference}"
        rec = {
            "id": "carrion-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
            "fuente": "tablon_electronico_municipal",
            "sede": host,
            "referencia": reference,
            "expediente": reference,
            "titulo": title,
            "descripcion": title,
            "categoria": origin or None,
            "procedimiento": procedure or None,
            "fecha_publicacion": _iso(published),
            "fecha_fin": _iso(expires),
            "url": attachment_url,
            "url_permanente": permanent_url,
            "celdas": {"codigo_entidad": entity, "origen": origin, "fecha_fuente": published,
                       "caducidad_fuente": expires, "estado_diligencia": cells[8].get_text(" ", strip=True)},
        }
        rows.append(rec)
    return rows, _next_page(soup, page_url)


class CarrionDeLosCespedesAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str = "carrion-de-los-cespedes", config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.carriondeloscespedes.es/")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-carrion/1.0"})
        url: str | None = board_url
        seen_urls: set[str] = set()
        records: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        while url and pages < MAX_PAGES:
            if url in seen_urls:
                truncated = True
                break
            seen_urls.add(url)
            try:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != urlparse(board_url).hostname:
                    raise ValueError("Redirección fuera de la sede municipal")
                response.encoding = response.apparent_encoding
                page_rows, next_url = parse_page(response.text, response.url)
            except Exception:
                if pages == 0:
                    raise
                truncated = True
                break
            pages += 1
            for record in page_rows:
                records.setdefault(record["id"], record)
            url = next_url
        if url:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, pages - 1), truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
