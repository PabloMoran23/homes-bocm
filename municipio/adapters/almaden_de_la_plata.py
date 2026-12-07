"""Capture of Almadén de la Plata's public notice boards and planning coverage."""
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

WEB_BOARD = "https://almadendelaplata.es/es/ayuntamiento/tablon-de-anuncios/"
ETABLON_BOARD = "https://sede.almadendelaplata.es/tablon-1.0/do/entradaPublica?ine=41009"
USER_AGENT = "homes-municipio-almaden-de-la-plata/1.0"
DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2})(?::(\d{2}))?)?")
ATTACHMENT = re.compile(r"\.(?:pdf|docx?|xlsx?|odt|ods|zip|jpg|jpeg|png)(?:$|\?)", re.I)
EXPEDIENTE = re.compile(
    r"\b(?:expediente|expte\.?|expediente\s+n[uú]mero)\s*(?:n[oº°.]?\s*)?[:#-]?\s*([A-Z0-9][A-Z0-9._/-]{2,})",
    re.I,
)


def _iso(value: str) -> str | None:
    match = DATE.search(value or "")
    if not match:
        return None
    day, month, year = (int(match.group(i)) for i in (1, 2, 3))
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _stable(prefix: str, value: str) -> str:
    return f"{prefix}-" + hashlib.sha256(value.encode("utf-8")).hexdigest()[:24]


def _date_range(text: str) -> tuple[str | None, str | None]:
    values = [_iso(m.group(0)) for m in DATE.finditer(text)]
    values = [value for value in values if value]
    return (values[0] if values else None, values[1] if len(values) > 1 else None)


def parse_municipal_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse one municipal archive page, including its official detail links."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    pages: list[str] = []
    for anchor in soup.select("h3.tiles a[href]"):
        title = anchor.get_text(" ", strip=True)
        detail_url = urljoin(page_url, anchor["href"])
        if not title or urlparse(detail_url).hostname not in {"almadendelaplata.es", "www.almadendelaplata.es"}:
            continue
        block = anchor.find_parent("div", class_="col-md-9")
        text = block.get_text(" ", strip=True) if block else ""
        start, end = _date_range(text)
        paragraphs = block.find_all("p") if block else []
        description = " ".join(p.get_text(" ", strip=True) for p in paragraphs[1:]).strip() or None
        expediente_match = EXPEDIENTE.search(text)
        path_slug = urlparse(detail_url).path.rstrip("/").rsplit("/", 1)[-1]
        identity = f"web|{path_slug}|{start or ''}|{end or ''}"
        records.append({
            "id": _stable("adp-web", identity), "fuente_portal": "web_municipal",
            "fuente_url": WEB_BOARD, "url": detail_url, "titulo": title,
            "fecha_publicacion": start, "fecha_fin": end,
            "descripcion": description, "expediente": expediente_match.group(1) if expediente_match else None,
            "adjuntos": [],
        })
    for anchor in soup.select('a[href*="page="]'):
        target = urljoin(page_url, anchor["href"])
        number = parse_qs(urlparse(target).query).get("page", [None])[0]
        if number and number.isdigit():
            # The unparameterized URL is the same first page as ?page=1.
            pages.append(WEB_BOARD if number == "1" else target)
    return records, pages


def parse_etablon(page: str, board_url: str) -> tuple[list[dict[str, Any]], bool]:
    """Parse INPRO's municipality-specific public board without category filters."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table#row")
    if table is None:
        raise ValueError("La respuesta de INPRO no incluye el listado público")
    records: list[dict[str, Any]] = []
    for tr in table.select("tbody tr"):
        cells = [td.get_text(" ", strip=True) for td in tr.find_all("td", recursive=False)]
        if len(cells) < 12 or cells[0] != "41009":
            continue
        reference, category, notice_url = cells[1], cells[2], cells[3]
        title, origin, published, permanent, expiry, published_code = (
            cells[5], cells[6], cells[7], cells[9], cells[10], cells[11]
        )
        if not title or not reference:
            continue
        absolute_url = urljoin(board_url, notice_url)
        records.append({
            "id": _stable("adp-etablon", f"41009|{reference}"),
            "fuente_portal": "etablon_inpro", "fuente_url": board_url,
            "url": absolute_url, "url_permanente": urljoin(board_url, permanent) if permanent else None,
            "titulo": title, "categoria": category or None, "origen": origin or None,
            "referencia": reference, "fecha_publicacion": _iso(published),
            "fecha_fin": _iso(expiry), "codigo_publicacion": published_code or None,
            "adjuntos": [absolute_url],
        })
    pager = " ".join(el.get_text(" ", strip=True) for el in soup.select(".displaytag"))
    has_next = bool(re.search(r"(?:>|&gt;)\s*(?:\]|$)", pager)) and not bool(re.search(r"mostrando todos", pager, re.I))
    return records, has_next


def _dedupe_union(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Merge mirror records by title and documented dates, retaining source links."""
    merged: dict[tuple[str, str, str], dict[str, Any]] = {}
    for record in records:
        title_key = re.sub(r"\s+", " ", record.get("titulo", "")).strip().casefold()
        key = (title_key, record.get("fecha_publicacion") or "", record.get("fecha_fin") or "")
        if not title_key:
            key = (record["id"], "", "")
        old = merged.get(key)
        if old is None:
            merged[key] = dict(record)
            merged[key]["fuentes"] = [{"fuente": record["fuente_portal"], "url": record["url"], "tablon": record["fuente_url"]}]
            continue
        source_ref = {"fuente": record["fuente_portal"], "url": record["url"], "tablon": record["fuente_url"]}
        if source_ref not in old["fuentes"]:
            old["fuentes"].append(source_ref)
        for field in ("categoria", "procedimiento", "origen", "referencia", "url_permanente", "codigo_publicacion"):
            if not old.get(field) and record.get(field):
                old[field] = record[field]
        old["adjuntos"] = list(dict.fromkeys([*(old.get("adjuntos") or []), *(record.get("adjuntos") or [])]))
    return list(merged.values())


class AlmadenDeLaPlataAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://almadendelaplata.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        limit = int(self.config.get("max_archive_pages", 100))
        queue = [WEB_BOARD]
        seen_pages: set[str] = set()
        records: list[dict[str, Any]] = []
        truncated = False
        while queue:
            url = queue.pop(0)
            normalized = url.split("#", 1)[0]
            if normalized in seen_pages:
                truncated = True
                continue
            if len(seen_pages) >= limit:
                truncated = True
                break
            seen_pages.add(normalized)
            response = session.get(normalized, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname not in {"almadendelaplata.es", "www.almadendelaplata.es"}:
                truncated = True
                continue
            page_records, page_links = parse_municipal_page(response.text, response.url)
            if not page_records:
                raise ValueError(f"Página municipal sin anuncios reconocibles: {normalized}")
            records.extend(page_records)
            for link in page_links:
                if link not in seen_pages and link not in queue:
                    queue.append(link)

        # Visit official detail pages to retain the published file links.
        for record in records:
            try:
                response = session.get(record["url"], timeout=30)
                response.raise_for_status()
                detail = BeautifulSoup(response.text, "html.parser")
                files = []
                content = detail.select_one(".detail-content") or detail
                detail_text = re.sub(r"\s+", " ", content.get_text(" ", strip=True)).strip()
                detail_expediente = EXPEDIENTE.search(detail_text)
                if detail_expediente:
                    record["expediente"] = detail_expediente.group(1)
                if not record.get("descripcion"):
                    cleaned = detail_text.replace(record["titulo"], "", 1).strip()
                    cleaned = re.sub(r"\?{2,}label\.link\.[a-z]+\?{2,}", "", cleaned, flags=re.I)
                    record["descripcion"] = cleaned or None
                for anchor in content.select("a[href]"):
                    if anchor.find_parent(class_="hero-detail"):
                        continue
                    target = urljoin(response.url, anchor["href"])
                    host = urlparse(target).hostname or ""
                    if ATTACHMENT.search(target) and (host.endswith("almadendelaplata.es") or host.endswith("a21provinciasevilla.es")):
                        files.append(target)
                record["adjuntos"] = list(dict.fromkeys(files))
                record["descripcion"] = record.get("descripcion") or None
            except requests.RequestException:
                truncated = True

        # The second source is the dedicated municipal INPRO board, hosted by
        # Diputación. Keep its default "all categories" selection unchanged.
        etablon_url = ETABLON_BOARD
        response = session.get(etablon_url, timeout=30)
        response.raise_for_status()
        if urlparse(response.url).hostname != "sede.almadendelaplata.es":
            truncated = True
        else:
            board_records, has_next = parse_etablon(response.content.decode(response.encoding or "iso-8859-1", errors="replace"), response.url)
            records.extend(board_records)
            truncated = truncated or has_next
        return BoardResult(board_url=board_url, anuncios=_dedupe_union(records), clicks=max(0, len(seen_pages) - 1), truncated=truncated)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
