"""Read the Bimenes official Sedipualba notice board and public archive."""
from __future__ import annotations

import json
import re
from datetime import date
from typing import Any
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.gestiona_board import BoardResult

BOARD_URL = "https://bimenes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx"
ARCHIVE_URL = BOARD_URL + "?pub=false"
HOST = "bimenes.sedelectronica.e-ayuntamiento.es"
USER_AGENT = "homes-municipio-bimenes/1.0"
YEAR_SELECT = "ctl00$ctl00$cphM$cph$ddlAño"
PAGE_SELECT = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
SEARCH_BUTTON = "ctl00$ctl00$cphM$cph$btnBuscar"
_DMY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")



PLANNING_URL = "https://www.bimenes.es/pgou"

def parse_planning_inventory(page_html: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page_html, "html.parser")
    docs: dict[str, dict[str, str]] = {}
    for anchor in soup.select('a[href]'):
        url = urljoin(page_url, anchor["href"])
        parsed = urlparse(url)
        if parsed.hostname not in {"www.bimenes.es", "bimenes.es"}:
            continue
        if "/documents/" not in parsed.path and "/c/document_library/get_file" not in parsed.path:
            continue
        title = anchor.get_text(" ", strip=True)
        if title:
            docs.setdefault(url, {"titulo": title, "url": url})
    if not docs:
        raise ValueError("Official Bimenes PGO page exposed no planning documents")
    return [{
        "id": "bimenes-pgo-vigente", "municipio": "Bimenes", "codigo_ine": "33006",
        "titulo": "Plan General de Ordenación de Bimenes (PGO)",
        "tipo": "planeamiento_urbanistico", "url": page_url,
        "source": "ayuntamiento", "origen": "inventario_planeamiento_oficial",
        "documentos": list(docs.values()), "publication_ready": False,
        "geometry_status": "unavailable",
    }]

def _iso(value: str) -> str | None:
    match = _DMY.search(value or "")
    if not match:
        return None
    try:
        return date(*(int(part) for part in reversed(match.groups()))).isoformat()
    except ValueError:
        return None


def _hidden(soup: BeautifulSoup) -> dict[str, str]:
    return {str(node.get("name")): str(node.get("value") or "")
            for node in soup.select('input[type="hidden"][name]')}


def _label_value(soup: BeautifulSoup, label: str) -> str | None:
    """Find a value in the label/value tables used by Sedipualba detail pages."""
    needle = label.casefold().rstrip(":")
    for row in soup.select("tr"):
        cells = row.find_all(["th", "td"], recursive=False)
        if len(cells) >= 2 and cells[0].get_text(" ", strip=True).casefold().rstrip(":") == needle:
            value = cells[1].get_text(" ", strip=True)
            if value:
                return value
    return None


def _listing(soup: BeautifulSoup, page_url: str) -> tuple[list[dict[str, Any]], int]:
    rows: dict[str, dict[str, Any]] = {}
    links = soup.select('a[href*="anuncio.aspx?id="]')
    for anchor in links:
        url = urljoin(page_url, anchor.get("href", ""))
        parsed = urlparse(url)
        if parsed.hostname != HOST:
            continue
        match = re.search(r"(?:^|&)id=(\d+)", parsed.query)
        if not match:
            continue
        notice_id = match.group(1)
        row = anchor.find_parent("tr")
        context = row.get_text(" ", strip=True) if row else anchor.parent.get_text(" ", strip=True)
        dates = [_iso(item.group(0)) for item in _DMY.finditer(context)]
        dates = [item for item in dates if item]
        cells = row.find_all("td", recursive=False) if row else []
        clean_title = (cells[2].get_text(" ", strip=True) if len(cells) >= 3
                       else anchor.get("title", "") or anchor.get_text(" ", strip=True))
        rows[notice_id] = {
            "id": f"bimenes-sedipualba-{notice_id}",
            "fuente": "sedipualba",
            "documento_id": notice_id,
            "url": url.split("#", 1)[0],
            "titulo": clean_title,
            "fecha_publicacion": dates[0] if dates else None,
            "fecha_fin": dates[1] if len(dates) > 1 else None,
            "archivo": None,
            "categoria": None,
            "descripcion": None,
            "procedimiento": None,
            "adjuntos": [],
        }
    page_select = soup.find("select", attrs={"name": PAGE_SELECT})
    page_count = len(page_select.find_all("option")) if page_select else 1
    return list(rows.values()), page_count


def _postback(session: requests.Session, url: str, soup: BeautifulSoup, control: str,
              value: str, *, submit: bool = False) -> BeautifulSoup:
    data = _hidden(soup)
    data.update({"__EVENTTARGET": control if not submit else "",
                 "__EVENTARGUMENT": ""})
    data[control] = value
    if submit:
        data[SEARCH_BUTTON] = "Buscar"
    response = session.post(url, data=data, timeout=40)
    response.raise_for_status()
    if urlparse(response.url).hostname != HOST:
        raise ValueError(f"Unexpected notice board redirect: {response.url}")
    return BeautifulSoup(response.content, "html.parser")


def _detail(session: requests.Session, record: dict[str, Any]) -> None:
    response = session.get(record["url"], timeout=40)
    response.raise_for_status()
    if urlparse(response.url).hostname != HOST:
        raise ValueError(f"Unexpected notice detail redirect: {response.url}")
    soup = BeautifulSoup(response.content, "html.parser")
    title_node = soup.select_one("#leer h2, .tituloAnuncio, #ctl00_ctl00_cphM_cph_lblTitulo")
    if title_node:
        title = title_node.get_text(" ", strip=True)
        if title:
            record["titulo"] = title
    body = soup.get_text(" ", strip=True)
    if "Código de anuncio:" not in body and "Documentos del anuncio" not in body:
        raise ValueError(f"Unexpected notice detail page: {record['url']}")
    for field, labels in {
        "categoria": ("Área", "Categoría", "Categoria"),
        "procedimiento": ("Procedimiento",),
        "archivo": ("Expediente",),
        "descripcion": ("Descripción", "Descripcion"),
    }.items():
        for label in labels:
            value = _label_value(soup, label)
            if value:
                record[field] = value
                break
    attachments = []
    for block in soup.select(".adjunto"):
        title_node = block.select_one(".adjunto-titulo")
        title = title_node.get_text(" ", strip=True) if title_node else record["titulo"]
        anchor = block.select_one('a[href*="documento.aspx"]')
        target = anchor.get("href") if anchor else block.get("data-clickable-url")
        if target:
            href = urljoin(record["url"], target)
            if urlparse(href).hostname == HOST and "/documento.aspx" in urlparse(href).path:
                attachments.append({"titulo": title, "url": href})
    record["adjuntos"] = list({item["url"]: item for item in attachments}.values())


class BimenesAyuntamientoAdapter:
    """Public read-only reader for current notices and all archive years/pages."""

    def __init__(self, slug: str = "bimenes", config: dict[str, Any] | None = None,
                 base_url: str = "") -> None:
        self.slug = slug
        self.config = config or {}
        self.base_url = base_url

    def update_proyectos(self, out_jsonl: Path, state_path: Path | None = None) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=40, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname not in {"www.bimenes.es", "bimenes.es"}:
            raise ValueError(f"Unexpected planning page redirect: {response.url}")
        rows = parse_planning_inventory(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "count": len(rows), "publication_ready": False, "coverage": "official_pgo_document_inventory"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self.update_proyectos(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path | None = None) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "skipped", "count": 0, "reason": "No public register of granted municipal licences was verified"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self.update_licencias(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != HOST:
            raise ValueError(f"Unexpected Bimenes notice board URL: {board_url}")
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        records: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False
        seen_page_keys: set[tuple[str, tuple[str, ...]]] = set()

        def collect_page(soup: BeautifulSoup, page_url: str) -> tuple[BeautifulSoup, int]:
            nonlocal pages_visited, truncated
            rows, page_count = _listing(soup, page_url)
            pages_visited += 1
            for row in rows:
                records.setdefault(row["id"], row)
            key = (page_url, tuple(sorted(row["id"] for row in rows)))
            if key in seen_page_keys:
                truncated = True
            seen_page_keys.add(key)
            return soup, page_count

        try:
            current = session.get(board_url, timeout=40)
            current.raise_for_status()
            if urlparse(current.url).hostname != HOST:
                raise ValueError(f"Unexpected notice board redirect: {current.url}")
            current_soup = BeautifulSoup(current.content, "html.parser")
            initial, current_pages = collect_page(current_soup, board_url)
            for page_index in range(1, current_pages):
                current_soup = _postback(session, board_url, current_soup, PAGE_SELECT, str(page_index))
                collect_page(current_soup, board_url)

            archive_url = urljoin(board_url, "default.aspx?pub=false") if board_url.endswith("/") else urljoin(board_url.rsplit("/", 1)[0] + "/", "default.aspx?pub=false")
            archive_response = session.get(archive_url, timeout=40)
            archive_response.raise_for_status()
            if urlparse(archive_response.url).hostname != HOST:
                raise ValueError(f"Unexpected archive redirect: {archive_response.url}")
            archive_soup = BeautifulSoup(archive_response.content, "html.parser")
            year_select = archive_soup.find("select", attrs={"name": YEAR_SELECT})
            years = [opt.get("value") for opt in year_select.find_all("option") if opt.get("value")] if year_select else []
            if not years:
                truncated = True
            for year in years:
                year_soup = _postback(session, archive_url, archive_soup, YEAR_SELECT, str(year), submit=True)
                rows, page_count = _listing(year_soup, archive_url)
                pages_visited += 1
                for row in rows:
                    records.setdefault(row["id"], row)
                # Explicit empty-result text confirms that year has no archived records.
                if not rows and "no se han encontrado anuncios" not in year_soup.get_text(" ", strip=True).casefold():
                    truncated = True
                page_key = (f"{archive_url}?year={year}", tuple(sorted(row["id"] for row in rows)))
                if page_key in seen_page_keys:
                    truncated = True
                seen_page_keys.add(page_key)
                for page_index in range(1, page_count):
                    page_soup = _postback(session, archive_url, year_soup, PAGE_SELECT, str(page_index))
                    page_rows, _ = _listing(page_soup, archive_url)
                    pages_visited += 1
                    if not page_rows:
                        truncated = True
                    for row in page_rows:
                        records.setdefault(row["id"], row)
                    key = (f"{archive_url}?year={year}", tuple(sorted(row["id"] for row in page_rows)))
                    if key in seen_page_keys:
                        truncated = True
                    seen_page_keys.add(key)
        except Exception:
            return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=pages_visited, truncated=True)

        # Notice detail pages carry their attached published files and any extra metadata.
        for record in list(records.values()):
            try:
                _detail(session, record)
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()),
                           clicks=pages_visited, truncated=truncated)
