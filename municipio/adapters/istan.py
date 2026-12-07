"""Read the official Istán municipal notice board hosted by Diputación de Málaga."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.malaga.es/istan/tablon-de-anuncios/"
USER_AGENT = "homes-municipio-istan/1.0"


def _iso(value: str) -> str | None:
    match = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", value)
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        from datetime import date
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _cell(row, marker: str) -> str:
    for cell in row.find_all("td", recursive=False):
        label = cell.select_one(".mobile")
        if label and marker.casefold() in label.get_text(" ", strip=True).casefold():
            clone = BeautifulSoup(str(cell), "html.parser")
            for item in clone.select(".mobile"):
                item.decompose()
            return clone.get_text(" ", strip=True)
    return ""


def parse_board_page(document: str, page_url: str, *, expected_host: str) -> tuple[list[dict[str, Any]], str | None]:
    soup = BeautifulSoup(document, "html.parser")
    rows = []
    for tr in soup.select("table.grid tr"):
        title = _cell(tr, "título")
        if not title:
            continue
        form = tr.select_one('form input[name="ID"]')
        source_id = form.get("value", "").strip() if form else ""
        date_text = _cell(tr, "fecha")
        desc = _cell(tr, "descripción")
        unit = _cell(tr, "unidad tramitadora")
        key_source = source_id or "|".join((title, date_text, unit, desc))
        rows.append({
            "id": "istan-board-" + hashlib.sha256(key_source.encode("utf-8")).hexdigest()[:24],
            "fuente": "tablon_istan_diputacion_malaga",
            "sede": expected_host,
            "documento_id": source_id or None,
            "url": page_url,
            "titulo": title,
            "fecha_publicacion": _iso(date_text),
            "unidad_tramitadora": unit or None,
            "descripcion": desc or None,
            "adjuntos": [],
        })
    next_url = None
    for anchor in soup.select('a[rel~="next"][href], .pagination a[href], a[href*="page="]'):
        label = " ".join((anchor.get_text(" ", strip=True), anchor.get("aria-label", ""), anchor.get("title", ""))).casefold()
        if "next" in anchor.get("rel", []) or "siguiente" in label or "»" in label or "›" in label:
            candidate = urljoin(page_url, anchor["href"])
            parsed = urlparse(candidate)
            if parsed.scheme in {"http", "https"} and parsed.netloc == expected_host:
                next_url = candidate
                break
    return rows, next_url


class IstanAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        expected_host = urlparse(BOARD_URL).netloc
        if urlparse(board_url).netloc != expected_host:
            raise ValueError(f"URL de tablón no oficial: {board_url}")
        headers = {"User-Agent": str(self.config.get("user_agent") or USER_AGENT)}
        found: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        url: str | None = board_url
        truncated = False
        while url and len(visited) < 100:
            if url in visited:
                truncated = True
                break
            visited.add(url)
            response = requests.get(url, headers=headers, timeout=30)
            if response.url != url and urlparse(response.url).netloc != expected_host:
                truncated = True
                break
            if response.status_code != 200:
                truncated = True
                break
            page_rows, next_url = parse_board_page(response.text, response.url, expected_host=expected_host)
            if not page_rows and not found and "Tablón de Anuncios" not in response.text:
                truncated = True
                break
            for row in page_rows:
                found.setdefault(row["id"], row)
            url = next_url
        if url:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(found.values()), clicks=max(0, len(visited) - 1), truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un feed municipal fiable de proyectos de planeamiento."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
