"""Lectores públicos de los tablones oficiales del Ayuntamiento de Espera."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse, parse_qs

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

MUNICIPAL_BOARD = "https://www.espera.es/ayuntamiento/tablon-de-anuncios"
SEDE_BOARD = "https://sede.espera.es/edictos/publico?idOrgan=19"
HEADERS = {"User-Agent": "homes-municipio-espera/1.0 (public notice capture)"}


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_municipal_page(document: str, page_url: str) -> tuple[list[dict], list[str]]:
    soup = BeautifulSoup(document, "html.parser")
    rows = []
    for row in soup.select(".items-row, .cat-list-row, tr"):
        a = row.select_one("a[href]")
        if not a:
            continue
        title = a.get_text(" ", strip=True)
        target = urljoin(page_url, a["href"])
        if not title or urlparse(target).hostname not in {"www.espera.es", "espera.es"}:
            continue
        if "/ayuntamiento/tablon-de-anuncios" not in urlparse(target).path:
            continue
        parsed_target = urlparse(target)
        query = parse_qs(parsed_target.query)
        # Exclude table headings, pager links, and other controls that point
        # back to the listing rather than to an individual notice.
        if not query.get("id") and not re.search(r"/\d+-[^/]+$", parsed_target.path):
            continue
        text = row.get_text(" ", strip=True)
        match = re.search(r"(\d{1,2})\s+([A-Za-záéíóúñ]+)\s+(\d{4})", text)
        date = None
        if match:
            months = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
                      "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
            try:
                date = datetime(int(match.group(3)), months[match.group(2).lower()], int(match.group(1))).date().isoformat()
            except (ValueError, KeyError):
                pass
        canonical = target
        ident = "espera-web-" + hashlib.sha256(canonical.encode()).hexdigest()[:20]
        rows.append({"id": ident, "fuente": "web_municipal", "url": canonical,
                     "url_fuente": page_url, "titulo": title, "fecha_publicacion": date})
    starts = []
    for a in soup.select("a[href]"):
        href = a.get("href", "")
        if "start=" in href:
            starts.append(urljoin(page_url, href))
    return rows, starts


def parse_sede_page(document: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(document, "html.parser")
    output = []
    for row in soup.select("#fila tbody tr"):
        cells = row.find_all("td", recursive=False)
        if len(cells) < 4:
            continue
        reference = cells[0].get_text(" ", strip=True)
        if not reference:
            continue
        title = cells[3].get_text(" ", strip=True)
        actions = {a.get("title", "").lower(): urljoin(page_url, a.get("href", "")) for a in row.select("a[href]")}
        detail = next((v for k, v in actions.items() if "ver" == k), None)
        pdf = next((v for k, v in actions.items() if "descargar" in k), None)
        output.append({"id": "espera-epicsa-" + reference.lower(), "fuente": "sede_epicsa",
                       "referencia": reference, "url": detail or pdf or page_url,
                       "url_fuente": page_url, "titulo": title,
                       "fecha_publicacion": _iso(cells[1].get_text(" ", strip=True)),
                       "fecha_fin": _iso(cells[2].get_text(" ", strip=True)),
                       "adjuntos": ([{"titulo": "Descargar PDF", "url": pdf}] if pdf else [])})
    return output


class EsperaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update(HEADERS)
        unique: dict[str, dict] = {}
        visited: set[str] = set()
        truncated = False
        pending = [board_url]
        while pending:
            current = pending.pop(0)
            canonical_page = current.split("#", 1)[0]
            if canonical_page in visited:
                truncated = True
                break
            visited.add(canonical_page)
            response = session.get(current, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname not in {"www.espera.es", "espera.es"}:
                truncated = True
                break
            rows, next_urls = parse_municipal_page(response.text, response.url)
            if not rows:
                truncated = True
                break
            for record in rows:
                unique.setdefault(record["id"], record)
            for url in next_urls:
                key = url.split("#", 1)[0]
                if key not in visited and key not in pending:
                    pending.append(url)
            if len(visited) > 400:
                truncated = True
                break
        # Official electronic seat board is a dedicated municipal mirror.
        try:
            response = session.get(SEDE_BOARD, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != "sede.espera.es":
                raise ValueError("unexpected seat redirect")
            seat_rows = parse_sede_page(response.text, response.url)
            if not seat_rows:
                raise ValueError("seat returned no parseable edict rows")
            for record in seat_rows:
                unique.setdefault(record["id"], record)
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(unique.values()), clicks=max(0, len(visited)-1), truncated=truncated)

    def _disabled(self, path: Path) -> dict:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path): return self._disabled(out_jsonl)
    def update_licencias(self, out_jsonl: Path, state_path: Path): return self._disabled(out_jsonl)
    def backfill_proyectos(self, out_jsonl: Path): return self._disabled(out_jsonl)
    def update_proyectos(self, out_jsonl: Path, state_path: Path): return self._disabled(out_jsonl)
