"""Public notices from Fuente-Álamo's official Sedipualba board and archive."""
from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://fuente-alamo.sedipualba.es/tablondeanuncios/default.aspx"
RSS = "https://fuente-alamo.sedipualba.es/tablondeanuncios/tablon_rss.aspx"
HOST = "fuente-alamo.sedipualba.es"
PAGE_SELECT = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
MAX_PAGES_PER_LIST = 50
USER_AGENT = "homes-municipio-anuncios/1.0"
_DMY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")


def _iso(value: str | None) -> str | None:
    match = _DMY.search(value or "")
    if not match:
        return None
    try:
        return datetime(*(int(x) for x in (match.group(3), match.group(2), match.group(1)))).date().isoformat()
    except ValueError:
        return None


def parse_listing(page: str, page_url: str = BOARD) -> tuple[list[dict[str, Any]], int, int]:
    """Return public rows, declared page count and selected zero-based page."""
    soup = BeautifulSoup(page, "html.parser")
    selector = soup.select_one(f"select#{PAGE_SELECT.replace('$', '_')}")
    options = selector.select("option") if selector else []
    total = len(options) or 1
    selected = next((i for i, option in enumerate(options) if option.has_attr("selected")), 0)
    records: list[dict[str, Any]] = []
    for row in soup.select("tr.clickable"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        url = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(url)
        if parsed.hostname != HOST or not parsed.path.endswith("/anuncio.aspx"):
            continue
        doc_id = (parsed.query and re.search(r"(?:^|&)id=(\d+)(?:&|$)", parsed.query))
        if not doc_id:
            continue
        cells = row.find_all("td", recursive=False)
        title = (link.select_one("img").get("alt", "") if link.select_one("img") else "")
        if not title and len(cells) >= 3:
            title = cells[2].get_text(" ", strip=True)
        dates = cells[1].get_text(" ", strip=True) if len(cells) > 1 else ""
        # _DMY.findall returns tuples; parse directly while retaining only explicit dates.
        date_values = []
        for day, month, year in _DMY.findall(dates):
            try:
                date_values.append(datetime(int(year), int(month), int(day)).date().isoformat())
            except ValueError:
                continue
        identity = doc_id.group(1)
        record: dict[str, Any] = {
            "id": f"fuente-alamo-sedipualba-{identity}",
            "fuente": "sedipualba",
            "documento_id": identity,
            "url": url,
            "url_fuente": url,
            "titulo": title.strip(),
        }
        if date_values:
            record["fecha_publicacion"] = date_values[0]
        if len(date_values) > 1:
            record["fecha_fin"] = date_values[1]
        if title.strip():
            records.append(record)
    return records, total, selected


def parse_detail(page: str, record: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    exposed = re.search(r"Expuesto actualmente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    historic = re.search(r"Expuesto anteriormente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})\s+al\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    dates = historic.groups() if historic else ((exposed.group(1),) if exposed else ())
    if dates:
        record["fecha_publicacion"] = _iso(dates[0])
    if len(dates) > 1:
        record["fecha_fin"] = _iso(dates[1])
    code = re.search(r"Código de anuncio:\s*(\d+)", text, re.I)
    if code:
        record["codigo_anuncio"] = code.group(1)
    # Keep the source's full text available as contextual description, excluding site chrome.
    marker = text.find("Expuesto actualmente")
    if marker < 0:
        marker = text.find("Expuesto anteriormente")
    if marker >= 0:
        record["descripcion"] = text[marker:]
    attachments = []
    for anchor in soup.select('a[href*="documento.aspx?id="]'):
        href = urljoin(record["url"], anchor.get("href", ""))
        if urlparse(href).hostname != HOST:
            continue
        container = anchor.find_parent(["li", "div", "tr"]) or anchor.parent
        label = container.get_text(" ", strip=True) if container else ""
        attachments.append({"titulo": label or anchor.get_text(" ", strip=True) or "Documento del anuncio", "url": href})
    if attachments:
        record["adjuntos"] = attachments
    # The board detail currently gives no category/procedure fields. Preserve them if a future
    # version labels them explicitly instead of inferring either from the title.
    for label, key in (("Categoría", "categoria"), ("Procedimiento", "procedimiento")):
        match = re.search(rf"{label}\s*:\s*([^:]+?)(?=\s+(?:Categoría|Procedimiento|Código de anuncio|Documentos del anuncio|Orden de publicación)|$)", text, re.I)
        if match and match.group(1).strip():
            record[key] = match.group(1).strip()
    timestamp = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2}:\d{2})", text, re.I)
    if timestamp:
        record["fecha_sello_publicacion"] = _iso(timestamp.group(1))
        record["hora_sello_publicacion"] = timestamp.group(2)
    return record


def _pages(session: requests.Session, list_url: str) -> tuple[list[dict[str, Any]], int, bool]:
    """Fetch every declared ASP.NET page, using its public viewstate postback."""
    try:
        response = session.get(list_url, timeout=30)
        response.raise_for_status()
    except requests.RequestException:
        return [], 0, True
    first_url = response.url
    page_html = response.text
    records, total, selected = parse_listing(page_html, first_url)
    if not records:
        raise ValueError(f"No se reconoce el listado oficial: {list_url}")
    if selected != 0:
        return records, 1, True
    if total > MAX_PAGES_PER_LIST:
        total = MAX_PAGES_PER_LIST
        truncated = True
    else:
        truncated = False
    visited = 1
    for index in range(1, total):
        soup = BeautifulSoup(page_html, "html.parser")
        form = soup.select_one("form#aspnetForm")
        if not form:
            truncated = True
            break
        data = {field.get("name"): field.get("value", "") for field in form.select('input[type="hidden"][name]')}
        data.update({"__EVENTTARGET": PAGE_SELECT, "__EVENTARGUMENT": "", PAGE_SELECT: str(index)})
        try:
            response = session.post(first_url, data=data, timeout=30, headers={"Referer": first_url})
            response.raise_for_status()
        except requests.RequestException:
            truncated = True
            break
        page_html = response.text
        batch, declared_total, selected = parse_listing(page_html, response.url)
        visited += 1
        if selected != index or declared_total < index + 1 or not batch:
            truncated = True
            break
        records.extend(batch)
    return records, visited, truncated


class FuenteAlamoAyuntamientoAdapter(AyuntamientoAdapter):
    """Reader for the municipal Sedipualba board, its RSS and public archive."""

    def __init__(self, slug: str = "fuente-alamo", config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://aytofuentealamo.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != HOST or not urlparse(board_url).path.startswith("/tablondeanuncios/"):
            raise ValueError(f"URL no oficial del tablón: {board_url}")
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        records: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        for list_url in (BOARD, BOARD + "?pub=false"):
            rows, count, partial = _pages(session, list_url)
            pages += count
            truncated = truncated or partial
            for row in rows:
                records.setdefault(row["id"], row)
        # RSS is an official supplemental list; union any RSS-only entries.
        try:
            response = session.get(RSS, timeout=30)
            response.raise_for_status()
            root = ET.fromstring(response.content)
            for item in root.findall("./channel/item"):
                title = (item.findtext("title") or "").strip()
                url = (item.findtext("link") or "").strip()
                parsed = urlparse(url)
                match = re.search(r"(?:^|&)id=(\d+)(?:&|$)", parsed.query)
                if parsed.hostname != HOST or not parsed.path.endswith("/anuncio.aspx") or not match or not title:
                    continue
                row = {"id": f"fuente-alamo-sedipualba-{match.group(1)}", "fuente": "sedipualba",
                       "documento_id": match.group(1), "url": url, "url_fuente": url, "titulo": title}
                row["fecha_publicacion"] = _iso(item.findtext("pubDate"))
                records.setdefault(row["id"], row)
        except (requests.RequestException, ET.ParseError):
            truncated = True
        # Capture full public detail metadata and document links for every union member.
        completed: list[dict[str, Any]] = []
        for index, row in enumerate(records.values()):
            if index:
                time.sleep(0.03)
            try:
                response = session.get(row["url"], timeout=30)
                response.raise_for_status()
                detail = parse_detail(response.text, dict(row))
                if "Documentos del anuncio" not in response.text:
                    truncated = True
                completed.append(detail)
            except requests.RequestException:
                truncated = True
                completed.append(row)
        return BoardResult(board_url=board_url, anuncios=completed, clicks=pages, truncated=truncated)

    # This municipality's project and licence feeds are not verified; the shared runner
    # never calls these while the manifest keeps both features disabled.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
