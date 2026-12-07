"""Olazti's public Sedipualba announcement board and retired-notice archive."""
from __future__ import annotations

import re
from datetime import date, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD = "https://sedeelectronica.olazti.es/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
RSS = "https://sedeelectronica.olazti.es/tablondeanuncios/tablon_rss.aspx"
HOST = "sedeelectronica.olazti.es"
_PAGE = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
_AREA = "ctl00$ctl00$cphM$cph$ddlArea"
_SEARCH = "ctl00$ctl00$cphM$cph$btnBuscar"
_EVENT = "__EVENTTARGET"
_ANNOUNCEMENT_ID = re.compile(r"(?:^|&)id=(\d+)(?:&|$)")
_DATE_RANGE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})\s*-\s*(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso(day: str, month: str, year: str) -> str | None:
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def _rss_iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return parsedate_to_datetime(value).astimezone(timezone.utc).date().isoformat()
    except (TypeError, ValueError, OverflowError):
        return None


def _records(page: str, base_url: str = BOARD) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.gridview")
    if table is None:
        content = soup.select_one("#contenido")
        if content and "no se han encontrado anuncios" in content.get_text(" ", strip=True).lower():
            return []
        raise ValueError("Olazti board response has no announcement list")
    result = []
    for row in table.select("tbody tr"):
        link = row.select_one("a[href]")
        if link is None:
            continue
        url = urljoin(base_url, link["href"])
        if urlparse(url).hostname != HOST or "/tablondeanuncios/anuncio.aspx" not in urlparse(url).path:
            continue
        match = _ANNOUNCEMENT_ID.search(urlparse(url).query)
        if not match:
            continue
        cells = row.find_all("td", recursive=False)
        date_text = cells[1].get_text(" ", strip=True) if len(cells) > 1 else ""
        title = cells[2].get_text(" ", strip=True) if len(cells) > 2 else ""
        dates = _DATE_RANGE.search(date_text)
        result.append({
            "id": f"olazti-anuncio-{match.group(1)}",
            "fuente": "sedipualba-olazti",
            "sede": HOST,
            "anuncio_id": match.group(1),
            "titulo": title,
            "url": url,
            "fecha_publicacion": _iso(*dates.groups()[:3]) if dates else None,
            "fecha_fin": _iso(*dates.groups()[3:]) if dates else None,
        })
    return result


def _page_options(page: str) -> tuple[int, int] | None:
    soup = BeautifulSoup(page, "html.parser")
    select = soup.find("select", attrs={"name": _PAGE})
    if select is None:
        return None
    options = select.find_all("option")
    if not options:
        return None
    try:
        current = int(select.find("option", selected=True)["value"])
        last = max(int(option["value"]) for option in options)
    except (TypeError, ValueError, KeyError):
        raise ValueError("Olazti board pagination selector is malformed")
    return current, last


def _hidden_fields(page: str) -> dict[str, str]:
    soup = BeautifulSoup(page, "html.parser")
    return {str(node.get("name")): str(node.get("value") or "")
            for node in soup.select('input[type="hidden"][name]')}


def _areas(page: str) -> list[tuple[str, str]]:
    soup = BeautifulSoup(page, "html.parser")
    select = soup.find("select", attrs={"name": _AREA})
    if select is None:
        return []
    return [(str(option.get("value") or ""), option.get_text(" ", strip=True))
            for option in select.find_all("option") if option.get("value")]


def _area_records(session: Any, url: str, area_id: str) -> tuple[list[dict[str, Any]], int, bool]:
    response = session.get(url, timeout=30)
    response.raise_for_status()
    data = _hidden_fields(response.text)
    data.update({_EVENT: "", "__EVENTARGUMENT": "", _AREA: area_id, _SEARCH: "Buscar"})
    filtered = session.post(url, data=data, timeout=30)
    filtered.raise_for_status()
    return _collect_pages(session, url, filtered.text)


def _collect_pages(session: Any, url: str, first: str) -> tuple[list[dict[str, Any]], int, bool]:
    """Collect an ASP.NET GridView from every page; return rows, visits, incomplete."""
    rows: dict[str, dict[str, Any]] = {}
    visits = 0
    body = first
    seen_signatures: set[tuple[int, tuple[str, ...]]] = set()
    while True:
        visits += 1
        page_rows = _records(body, url)
        signature = tuple(record["id"] for record in page_rows)
        options = _page_options(body)
        current, last = options if options is not None else (0, 0)
        key = (current, signature)
        if key in seen_signatures:
            return list(rows.values()), visits, True
        seen_signatures.add(key)
        for record in page_rows:
            rows.setdefault(record["id"], record)
        if options is None or current >= last:
            return list(rows.values()), visits, False
        data = _hidden_fields(body)
        data.update({_EVENT: _PAGE, "__EVENTARGUMENT": "", _PAGE: str(current + 1)})
        soup = BeautifulSoup(body, "html.parser")
        area_select = soup.find("select", attrs={"name": _AREA})
        if area_select is not None:
            selected_area = area_select.find("option", selected=True)
            if selected_area is not None:
                data[_AREA] = str(selected_area.get("value") or "")
        response = session.post(url, data=data, timeout=30)
        response.raise_for_status()
        body = response.text


def _details(session: Any, record: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    response = session.get(record["url"], timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    title = soup.select_one("#contenido h2")
    if title:
        record["titulo"] = title.get_text(" ", strip=True)
    code = soup.select_one("#ctl00_ctl00_cphM_cph_lblCodigo")
    if code:
        record["codigo_anuncio"] = code.get_text(" ", strip=True).removeprefix("Código de anuncio:").strip()
    exposure = soup.select_one("#contenido .fechas-exposicion")
    if exposure:
        record["descripcion"] = exposure.get_text(" ", strip=True)
    seal = soup.select_one("#ctl00_ctl00_cphM_cph_lblFechaHoraSello")
    if seal:
        match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", seal.get_text(" ", strip=True))
        if match:
            record["fecha_sello"] = _iso(*match.groups())
    docs = []
    for attachment in soup.select("#contenido .adjunto[data-clickable-url]"):
        label = attachment.select_one(".adjunto-titulo")
        target = attachment.get("data-clickable-url")
        if target:
            docs.append({"titulo": label.get_text(" ", strip=True) if label else "",
                         "url": urljoin(record["url"], target)})
    if docs:
        record["adjuntos"] = docs
    return record, soup.select_one("#contenido h2") is not None


class OlaztiAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the current board and the entire publicly paginated retired archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-olazti/1.0"})
        rows: dict[str, dict[str, Any]] = {}
        category_by_id: dict[str, set[str]] = {}
        pages = 0
        truncated = False
        # Current notices, RSS mirror, and the exposed archive are official lists.
        for url in (board_url, RSS, ARCHIVE):
            try:
                response = session.get(url, timeout=30)
                response.raise_for_status()
                available_areas = _areas(response.text) if url == ARCHIVE else []
                if url == RSS:
                    root = ElementTree.fromstring(response.content)
                    rss_items = root.findall("./channel/item")
                    for item in rss_items:
                        target = item.findtext("link") or ""
                        match = _ANNOUNCEMENT_ID.search(urlparse(target).query)
                        if match:
                            rows.setdefault(f"olazti-anuncio-{match.group(1)}", {
                                "id": f"olazti-anuncio-{match.group(1)}", "fuente": "sedipualba-olazti",
                                "sede": HOST, "anuncio_id": match.group(1), "titulo": item.findtext("title") or "",
                                "url": target, "fecha_publicacion": None, "fecha_fin": None,
                                "rss_fecha": _rss_iso(item.findtext("pubDate")),
                            })
                    continue
                records, visited, incomplete = _collect_pages(session, url, response.text)
                pages += visited
                truncated = truncated or incomplete
                for record in records:
                    if record["id"] in rows:
                        rows[record["id"]].update(record)
                    else:
                        rows[record["id"]] = record
            except Exception:
                truncated = True

        # The board's area selector is the only official per-notice category field.
        # Read each exposed area list and associate its original label by notice ID.
        for list_url in (board_url, ARCHIVE):
            try:
                if list_url == ARCHIVE and 'available_areas' not in locals():
                    initial = session.get(list_url, timeout=30)
                    initial.raise_for_status()
                    available_areas = _areas(initial.text)
                for area_id, area_name in available_areas:
                    area_rows, visited, incomplete = _area_records(session, list_url, area_id)
                    pages += visited
                    truncated = truncated or incomplete
                    for record in area_rows:
                        category_by_id.setdefault(record["id"], set()).add(area_name)
            except Exception:
                truncated = True

        for record_id, labels in category_by_id.items():
            if record_id in rows:
                rows[record_id]["categoria"] = sorted(labels)[0] if len(labels) == 1 else sorted(labels)

        # Detail pages carry official attachments, the publication seal and code.
        for key, record in list(rows.items()):
            try:
                enriched, valid = _details(session, record)
                if not valid:
                    truncated = True
                rows[key] = enriched
                pages += 1
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=pages, truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        raise NotImplementedError("No verified public licence register")

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        raise NotImplementedError("No verified planning feed; planning notices are captured from the full municipal board")

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
