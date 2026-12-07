"""Read Somiedo's current notice board and its official pre-2026 archive."""
from __future__ import annotations

import re
from datetime import date
from html import unescape
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

CURRENT_BOARD = "https://somiedo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx"
LEGACY_BOARD = "https://somiedo.sede.e-ayuntamiento.es/informacionpublica/infopublica.action"
LEGACY_EDICTOS = LEGACY_BOARD + "?edictos=1"
LEGACY_CAP = 100
CURRENT_CAP = 20
DATE_RE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
EMPTY_RE = re.compile(
    r"no (?:hay|existen) anuncios|sin anuncios publicados|no se han encontrado publicaciones|"
    r"no se ha encontrado ninguna publicación",
    re.I,
)


def _iso(value: str | None) -> str | None:
    match = DATE_RE.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _absolute(base: str, href: str) -> str | None:
    target = urljoin(base, unescape(href.strip()))
    if urlparse(target).scheme not in {"http", "https"}:
        return None
    return target


def _next_page(soup: BeautifulSoup, page_url: str) -> str | None:
    for anchor in soup.select("a[href]"):
        label = " ".join(anchor.get_text(" ", strip=True).lower().split())
        if anchor.get("rel") == ["next"] or label in {"siguiente", "next", "›", ">"}:
            target = _absolute(page_url, anchor["href"])
            if target and urlparse(target).netloc == urlparse(page_url).netloc:
                return target
    return None


def parse_current_page(markup: str, page_url: str) -> tuple[list[dict[str, Any]], bool]:
    soup = BeautifulSoup(markup, "html.parser")
    table = soup.select_one("table.gridview")
    if table is None:
        return [], bool(EMPTY_RE.search(soup.get_text(" ", strip=True)))
    rows: list[dict[str, Any]] = []
    for tr in table.select("tbody tr"):
        link = tr.select_one('a[href*="anuncio.aspx?id="]')
        cells = tr.find_all("td", recursive=False)
        if not link or len(cells) < 3:
            continue
        detail_url = _absolute(page_url, link.get("href", ""))
        match = re.search(r"[?&]id=(\d+)", detail_url or "")
        if not detail_url or not match:
            continue
        date_text = cells[1].get_text(" ", strip=True)
        dates = DATE_RE.findall(date_text)
        rows.append({
            "id": f"somiedo-sedipualba-{match.group(1)}",
            "fuente": "sede electrónica municipal (tablón vigente)",
            "origen_fuente": page_url,
            "documento_id": match.group(1),
            "url": detail_url,
            "titulo": cells[2].get_text(" ", strip=True),
            "fecha_publicacion": _iso("/".join(dates[0])) if dates else None,
            "fecha_fin": _iso("/".join(dates[1])) if len(dates) > 1 else None,
        })
    empty_confirmed = not rows and bool(EMPTY_RE.search(soup.get_text(" ", strip=True)))
    return rows, empty_confirmed


def parse_legacy_page(markup: str, page_url: str) -> tuple[list[dict[str, Any]], bool]:
    soup = BeautifulSoup(markup, "html.parser")
    tables = soup.select("table.listaPublicaciones")
    rows: list[dict[str, Any]] = []
    for table in tables:
        summary = str(table.get("summary") or "")
        group = re.search(r"Grupo\s+\d+\.\-\s*(.+)$", summary)
        for tr in table.select("tbody tr"):
            cells = tr.find_all("td", recursive=False)
            link = tr.select_one('a[href*="infopublica_ver.action"]')
            if len(cells) < 4 or not link:
                continue
            detail_url = _absolute(page_url, link.get("href", ""))
            match = re.search(r"[?&]id=(\d+)", detail_url or "")
            if not detail_url or not match:
                continue
            rows.append({
                "id": f"somiedo-archivo-sede-{match.group(1)}",
                "fuente": "sede electrónica municipal (archivo anterior al 04/06/2026)",
                "origen_fuente": page_url,
                "documento_id": match.group(1),
                "url": detail_url,
                "titulo": cells[0].get_text(" ", strip=True),
                "fecha_publicacion": _iso(cells[1].get_text(" ", strip=True)),
                "fecha_fin": _iso(cells[2].get_text(" ", strip=True)),
                "categoria": group.group(1).strip() if group else None,
            })
    # This legacy endpoint renders its complete result set in the response.
    # A missing results table is not evidence that the official archive is empty.
    confirmed_empty = bool(EMPTY_RE.search(soup.get_text(" ", strip=True)))
    return rows, confirmed_empty


def _enrich(row: dict[str, Any], markup: str, detail_url: str) -> None:
    soup = BeautifulSoup(markup, "html.parser")
    text = " ".join(soup.get_text(" ", strip=True).split())
    if row["fuente"].endswith("tablón vigente)"):
        row["descripcion"] = None
        stamp = re.search(r"Sello de tiempo\s+(\d{2}/\d{2}/\d{4})", text, re.I)
        if stamp:
            row["fecha_publicacion"] = _iso(stamp.group(1))
        code = re.search(r"Código de anuncio:\s*(\w+)", text, re.I)
        if code:
            row["expediente"] = code.group(1)
        attachments = [
            _absolute(detail_url, a["href"])
            for a in soup.select('a[href*="documento.aspx"]')
        ]
    else:
        fields: dict[str, str] = {}
        for tr in soup.select("table.bloque tr"):
            cells = tr.find_all(["th", "td"], recursive=False)
            if len(cells) >= 2:
                fields[cells[0].get_text(" ", strip=True).rstrip(":")] = cells[1].get_text(" ", strip=True)
        if fields.get("Contenido"):
            row["descripcion"] = fields["Contenido"]
        if fields.get("Fecha Publicación"):
            row["fecha_publicacion"] = _iso(fields["Fecha Publicación"])
        if fields.get("Fecha Publicación en Boletín"):
            row["fecha_boletin"] = _iso(fields["Fecha Publicación en Boletín"])
        attachments = [
            _absolute(detail_url, a["href"])
            for a in soup.select('a[href*="infopublica_descargar.action"]')
        ]
    row["adjuntos"] = list(dict.fromkeys(url for url in attachments if url))


class SomiedoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.somiedo.es")

    def read_anuncios(
        self, board_url: str, *, fetch: Callable[[str], str] | None = None
    ) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-somiedo/1.0")})
        timeout = float(self.config.get("timeout", 30))

        def network_fetch(url: str) -> str:
            response = session.get(url, timeout=timeout)
            response.raise_for_status()
            response.encoding = response.apparent_encoding or response.encoding
            return response.text

        fetch_page = fetch or network_fetch

        urls = [
            (board_url, "current", CURRENT_CAP),
            (LEGACY_BOARD, "legacy", LEGACY_CAP),
            (LEGACY_EDICTOS, "legacy", LEGACY_CAP),
        ]
        records: dict[str, dict[str, Any]] = {}
        visited: set[str] = set()
        truncated = False
        for start_url, kind, cap in urls:
            page_url: str | None = start_url
            source_seen: set[str] = set()
            pages = 0
            while page_url and pages < cap:
                if page_url in source_seen:
                    truncated = True
                    break
                source_seen.add(page_url)
                visited.add(page_url)
                pages += 1
                try:
                    markup = fetch_page(page_url)
                except Exception:
                    truncated = True
                    break
                soup = BeautifulSoup(markup, "html.parser")
                parsed, confirmed_empty = (
                    parse_current_page(markup, page_url)
                    if kind == "current" else parse_legacy_page(markup, page_url)
                )
                if not parsed and not confirmed_empty:
                    truncated = True
                    break
                for row in parsed:
                    records.setdefault(row["id"], row)
                next_url = _next_page(soup, page_url)
                if next_url in source_seen:
                    truncated = True
                    break
                page_url = next_url
            if page_url and pages >= cap:
                truncated = True

        # Fetch detail pages to retain official publication dates and files.
        for row in records.values():
            detail_url = row["url"]
            visited.add(detail_url)
            try:
                _enrich(row, fetch_page(detail_url), detail_url)
            except Exception:
                truncated = True
                row["adjuntos"] = []
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=len(visited), truncated=truncated)

    @staticmethod
    def _write_empty(out_jsonl):
        from pathlib import Path
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No current municipal planning-publication feed was found; the linked statutory plan is a static reference, not a live project register."}

    def backfill_proyectos(self, out_jsonl):
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl, state_path):
        return self._write_empty(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl, state_path):
        return self._write_empty(out_jsonl)
