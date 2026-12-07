"""Readers for Marinaleda's official eTablón and planning document inventory."""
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


BOARD = "https://sede.marinaleda.es/tablon-1.0/do/entradaPublica?ine=41061"
PLANNING = "https://marinaleda.es/es/transparencia/publicidad-activa/"
USER_AGENT = "homes-municipio-marinaleda/1.0"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2}):(\d{2}))?$")
_NEXT = {"siguiente", "next", "siguiente página", "next page", ">", "›", "»"}


def _iso_date(value: str) -> tuple[str | None, str | None]:
    match = _DMY.match(value.strip())
    if not match:
        return None, None
    day, month, year, hour, minute, second = match.groups()
    try:
        date = datetime(int(year), int(month), int(day)).date().isoformat()
    except ValueError:
        return None, None
    time = f"{int(hour):02}:{minute}:{second}" if hour is not None else None
    return date, time


def parse_board_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str], bool]:
    """Return page records, next-page links, and whether the source confirms an empty list."""
    soup = BeautifulSoup(page, "html.parser")
    table = next((t for t in soup.find_all("table") if any(
        "Extracto" in th.get_text(" ", strip=True) for th in t.select("th")
    )), None)
    records: list[dict[str, Any]] = []
    if table:
        for row in table.select("tbody tr"):
            cells = row.find_all("td", recursive=False)
            values = [cell.get_text(" ", strip=True) for cell in cells]
            if len(values) < 12 or not values[1] or not values[3]:
                continue
            ine, reference, category, notice_path = values[:4]
            extract, origin, published, permanent_token, expires = values[5], values[6], values[7], values[9], values[10]
            if ine != "41061":
                continue
            document_url = urljoin(page_url, notice_path)
            publication_date, publication_time = _iso_date(published)
            expiration_date, _ = _iso_date(expires)
            permanent_url = urljoin(
                page_url,
                "/tablon-1.0/servlet/obtenerDocumentoUrlPermanente?pid=" + permanent_token,
            ) if permanent_token else None
            source_key = f"{ine}-{reference}"
            record: dict[str, Any] = {
                "id": f"marinaleda-etablon-{source_key}",
                "fuente": "etablon_inpro",
                "sede": "sede.marinaleda.es",
                "referencia": reference,
                "categoria": category,
                "titulo": extract,
                "descripcion": extract,
                "origen": origin,
                "url": document_url,
                "url_tablero": BOARD,
                "adjuntos": [{"titulo": "Edicto", "url": document_url}],
            }
            if publication_date:
                record["fecha_publicacion"] = publication_date
            if publication_time:
                record["hora_publicacion"] = publication_time
            if expiration_date:
                record["fecha_fin"] = expiration_date
            if permanent_url:
                record["url_permanente"] = permanent_url
            # The source provides no expediente field; the official reference is retained.
            records.append(record)

    next_urls: list[str] = []
    for link in soup.select("a[href]"):
        label = link.get_text(" ", strip=True).lower()
        href = urljoin(page_url, link["href"])
        query = parse_qs(urlparse(href).query)
        is_page = any(re.search(r"(?:^|-)p$", key, re.I) for key in query)
        if label in _NEXT or link.get("rel") == ["next"] or is_page:
            if href != page_url and urlparse(href).netloc == "sede.marinaleda.es":
                next_urls.append(href)
    # Displaytag sometimes renders page numbers without a semantic next label.
    # Follow the highest page number exposed by the current page; the visited set
    # prevents loops when a server repeats pagination controls.
    numbered: list[tuple[int, str]] = []
    for link in soup.select("a[href]"):
        query = parse_qs(urlparse(urljoin(page_url, link["href"])).query)
        if any(re.search(r"(?:^|-)p$", key, re.I) for key in query):
            for values in query.values():
                numbered.extend((int(value), urljoin(page_url, link["href"])) for value in values if value.isdigit())
    if numbered and not next_urls:
        next_urls.append(max(numbered)[1])
    count_text = " ".join(node.get_text(" ", strip=True) for node in soup.select(".labelControl"))
    confirmed_empty = not records and bool(re.search(r"Registros:\s*0\b|no existen anuncios|sin anuncios", count_text + " " + soup.get_text(" ", strip=True), re.I))
    return records, list(dict.fromkeys(next_urls)), confirmed_empty


def parse_planning_inventory(page: str, source_url: str = PLANNING) -> list[dict[str, Any]]:
    """Extract named municipal planning documents from its official transparency inventory."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    # Each document path is grouped under the portal's official Urbanismo
    # gallery. The page labels that category with an anchor, not a heading.
    for link in soup.select("a[href]"):
        title = link.get_text(" ", strip=True)
        target = urljoin(source_url, link["href"])
        path = urlparse(target).path.lower()
        if not title or not path.endswith(".pdf") or "/informacion-urbanistica-y-medio-ambiente/" not in path:
            continue
        key = "marinaleda-plan-" + hashlib.sha256(target.encode()).hexdigest()[:20]
        rows.setdefault(key, {
            "id": key, "municipio": "Marinaleda", "codigo_ine": "41061", "titulo": title,
            "tipo": "documento de planeamiento", "url": target, "inventory_url": source_url,
            "source": "ayuntamiento", "origen": "inventario_urbanismo_transparencia",
            "publication_ready": False, "geometry_status": "unavailable",
        })
    if not rows:
        raise ValueError("No named planning documents found in the official inventory")
    return list(rows.values())


class MarinaledaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        first = session.get(board_url, timeout=30)
        first.raise_for_status()
        if urlparse(first.url).hostname != "sede.marinaleda.es":
            raise ValueError(f"Unexpected eTablón redirect: {first.url}")
        records: dict[str, dict[str, Any]] = {}
        pending = [first.url]
        visited: set[str] = set()
        page_count = 0
        truncated = False
        while pending:
            url = pending.pop(0)
            if url in visited:
                truncated = True
                continue
            visited.add(url)
            if page_count >= 100:
                truncated = True
                break
            page_count += 1
            try:
                response = first if page_count == 1 else session.get(url, timeout=30)
                if page_count != 1:
                    response.raise_for_status()
            except requests.RequestException:
                if page_count == 1:
                    raise
                truncated = True
                break
            page_records, next_urls, confirmed_empty = parse_board_page(response.content.decode(response.encoding or "iso-8859-1", errors="replace"), url)
            for record in page_records:
                records.setdefault(record["id"], record)
            for target in next_urls:
                if target not in visited:
                    pending.append(target)
            if not page_records and not confirmed_empty and page_count == 1:
                raise ValueError("eTablón response has neither notices nor a confirmed empty listing")
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, page_count - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = parse_planning_inventory(response.text)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "official_current_planning_document_inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
