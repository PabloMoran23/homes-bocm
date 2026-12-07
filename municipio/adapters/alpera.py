"""Public Alpera notices from the official Sedipualba notice board."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://alpera.sedipualba.es/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
HOST = "alpera.sedipualba.es"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_ID = re.compile(r"[?&]id=(\d+)")
_MAX_PAGES = 100


def _iso(value: str) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    try:
        return datetime(*(int(x) for x in (match[3], match[2], match[1]))).date().isoformat()
    except ValueError:
        return None


def parse_notice_list(page: str, source_url: str = BOARD) -> tuple[list[dict[str, Any]], int]:
    """Parse one Sedipualba board/archive page and report its page count."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select('a[href*="anuncio.aspx?id="]'):
        target = urljoin(source_url, anchor.get("href", ""))
        parsed = urlparse(target)
        match = _ID.search(target)
        if parsed.hostname != HOST or not match:
            continue
        row = anchor.find_parent("tr")
        if row is None:
            continue
        image = anchor.select_one("img[alt]")
        title = image.get("alt", "").strip() if image else ""
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td", recursive=False)]
        row_text = " ".join(cells)
        dates = _DATE.findall(row_text)
        published = _iso("/".join(dates[0])) if dates else None
        end = _iso("/".join(dates[1])) if len(dates) > 1 else None
        if not title:
            title = next((cell for cell in cells if cell and not _DATE.search(cell)), "")
        if not title:
            continue
        key = match.group(1)
        rows[key] = {
            "id": f"alpera-sedipualba-{key}",
            "fuente": "sedipualba",
            "documento_id": key,
            "url": target,
            "url_tablero": BOARD,
            "titulo": title,
            "fecha_publicacion": published,
            "fecha_fin": end,
        }
    opts = soup.select('select[name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"] option')
    total = max((int(o.get("value", "0")) for o in opts if o.get("value", "").isdigit()), default=0) + 1
    return list(rows.values()), total


def _archive_post(session: requests.Session, page: str, url: str, index: int) -> str:
    soup = BeautifulSoup(page, "html.parser")
    form = soup.select_one("form#aspnetForm")
    select = soup.select_one('select[name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"]')
    if form is None or select is None:
        raise ValueError("El archivo no expone el formulario de paginación esperado")
    data = {field.get("name"): field.get("value", "") for field in form.select('input[name]')}
    for dropdown in form.select("select[name]"):
        selected = dropdown.select_one("option[selected]")
        data[dropdown["name"]] = selected.get("value", "") if selected else ""
    data[select["name"]] = str(index)
    data["__EVENTTARGET"] = select["name"]
    data["__EVENTARGUMENT"] = ""
    response = session.post(url, data=data, timeout=30)
    response.raise_for_status()
    return response.text


def collect_pages(first_page: str, page_loader: Callable[[int, str], str],
                  source_url: str = ARCHIVE, max_pages: int = _MAX_PAGES
                  ) -> tuple[list[dict[str, Any]], int, bool]:
    """Collect a numbered public list, stopping and marking unproven pages."""
    rows, total = parse_notice_list(first_page, source_url)
    seen = {row["documento_id"] for row in rows}
    visited = 1
    truncated = total > max_pages
    for index in range(1, min(total, max_pages)):
        try:
            page = page_loader(index, first_page)
            page_rows, observed_total = parse_notice_list(page, source_url)
        except Exception:
            truncated = True
            break
        visited += 1
        if observed_total != total or not page_rows:
            truncated = True
            break
        new = [row for row in page_rows if row["documento_id"] not in seen]
        if not new:
            truncated = True
            break
        rows.extend(new)
        seen.update(row["documento_id"] for row in new)
    return rows, visited, truncated


def _details(session: requests.Session, record: dict[str, Any]) -> None:
    """Add fields and attachments exposed on an official notice detail page."""
    response = session.get(record["url"], timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    for label, key in (("Categoría", "categoria"), ("Procedimiento", "procedimiento"),
                       ("Expediente", "expediente"), ("Descripción", "descripcion")):
        node = soup.find(string=re.compile(rf"^{label}\s*:?\s*$", re.I))
        if node:
            value = node.parent.find_next_sibling()
            if value and value.get_text(" ", strip=True):
                record[key] = value.get_text(" ", strip=True)
    attachments = []
    for anchor in soup.select('a[href*="documento.aspx"]'):
        url = urljoin(record["url"], anchor["href"])
        if urlparse(url).hostname == HOST:
            attachments.append({"titulo": anchor.get_text(" ", strip=True) or "Documento adjunto", "url": url})
    if attachments:
        record["adjuntos"] = attachments


def parse_rss(xml: str) -> list[dict[str, Any]]:
    """Parse Sedipualba's official RSS list without inferring end dates."""
    root = ET.fromstring(xml)
    rows = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        match = _ID.search(url)
        if not title or not match or urlparse(url).hostname != HOST:
            continue
        pub_date = item.findtext("pubDate") or ""
        try:
            published = datetime.strptime(pub_date, "%a, %d %b %Y %H:%M:%S %Z").date().isoformat()
        except ValueError:
            published = None
        key = match.group(1)
        rows.append({"id": f"alpera-sedipualba-{key}", "fuente": "sedipualba",
                     "documento_id": key, "url": url, "url_tablero": BOARD,
                     "titulo": title, "fecha_publicacion": published, "fecha_fin": None})
    return rows


class AlperaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != HOST:
            raise ValueError("URL de tablón Alpera no oficial")
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-alpera/1.0"})
        current_response = session.get(BOARD, timeout=30)
        current_response.raise_for_status()
        current, _ = parse_notice_list(current_response.text, BOARD)
        archive_response = session.get(ARCHIVE, timeout=30)
        archive_response.raise_for_status()
        archived, pages, truncated = collect_pages(
            archive_response.text,
            lambda index, first: _archive_post(session, first, ARCHIVE, index),
        )
        unique = {row["id"]: row for row in archived}
        unique.update({row["id"]: row for row in current})
        rss_url = "https://alpera.sedipualba.es/tablondeanuncios/tablon_rss.aspx"
        rss_response = session.get(rss_url, timeout=30)
        rss_response.raise_for_status()
        for row in parse_rss(rss_response.content.decode("iso-8859-1")):
            unique.setdefault(row["id"], row)
        records = list(unique.values())
        # Current notices and the first archive page are deduplicated by Sedipualba ID.
        for record in records:
            try:
                _details(session, record)
            except requests.RequestException:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=records,
                           clicks=max(0, pages - 1), truncated=truncated)

    def backfill_licencias(self, out_jsonl):
        return {"disabled": True, "rows": 0}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        return {"disabled": True, "rows": 0}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
