"""Public capture of Fuentealbilla's Sedipualba municipal notice board."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://fuentealbilla.sedipualba.es"
BOARD = BASE + "/tablondeanuncios/default.aspx?pub=false"
RSS = BASE + "/tablondeanuncios/tablon_rss.aspx"
PAGE_SELECT = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
PAGE_ID = "ctl00_ctl00_cphM_cph_ddlPaginaAnuncios"
DATE_RANGE = re.compile(r"(\d{1,2}/\d{1,2}/\d{4})(?:\s*-\s*(\d{1,2}/\d{1,2}/\d{4}))?")


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_list_page(page: str, page_url: str = BOARD) -> tuple[list[dict], int]:
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.tabla.gridview")
    if table is None:
        raise ValueError("La respuesta no contiene el listado oficial de anuncios")
    records = []
    for row in table.select("tr.stop-click-propagation"):
        link = row.select_one("a[href]")
        cells = row.find_all("td", recursive=False)
        if not link or len(cells) < 3:
            continue
        url = urljoin(page_url, link["href"])
        if urlparse(url).hostname != "fuentealbilla.sedipualba.es":
            continue
        title = link.select_one("img").get("alt", "").strip() if link.select_one("img") else cells[-1].get_text(" ", strip=True)
        raw_dates = cells[1].get_text(" ", strip=True)
        match = DATE_RANGE.search(raw_dates)
        item_id = re.search(r"[?&]id=(\d+)", url)
        if not title or not item_id:
            continue
        records.append({
            "id": "fuentealbilla-sedipualba-" + item_id.group(1),
            "fuente": "sedipualba_fuentealbilla",
            "sede": "fuentealbilla.sedipualba.es",
            "documento_id": item_id.group(1),
            "titulo": title,
            "url": url,
            "url_fuente": page_url,
            "fecha_inicio_exposicion": _iso(match.group(1)) if match else None,
            "fecha_fin_exposicion": _iso(match.group(2)) if match and match.group(2) else None,
        })
    selector = soup.find("select", id=PAGE_ID)
    total = len(selector.find_all("option")) if selector else 1
    return records, total


def parse_detail(page: str, record: dict) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    result = dict(record)
    heading = soup.select_one("#leer h2")
    if heading:
        result["titulo"] = heading.get_text(" ", strip=True)
    seal = soup.select_one("[id$='_lblFechaHoraSello']")
    if seal:
        try:
            stamp = datetime.strptime(seal.get_text(" ", strip=True), "%d/%m/%Y %H:%M")
            result["fecha_hora_sello"] = stamp.isoformat(timespec="minutes")
            result["fecha_publicacion"] = stamp.date().isoformat()
        except ValueError:
            pass
    description = soup.select_one("#leer > div[style*='background'] p")
    if description and description.get_text(" ", strip=True):
        result["descripcion"] = description.get_text(" ", strip=True)
    # Detail fields are labelled by the source; retain only explicit values.
    text = soup.select_one("#leer").get_text(" ", strip=True) if soup.select_one("#leer") else soup.get_text(" ", strip=True)
    for label, key in (("Expediente", "expediente"), ("Procedimiento", "procedimiento"), ("Categoría", "categoria"), ("Descripción", "descripcion")):
        m = re.search(rf"{label}\s*:?\s*(.{1,500}?)(?=\s+(?:Expediente|Procedimiento|Categoría|Descripción|Fecha de|Documentos adjuntos)\b|$)", text, re.I)
        if m:
            result[key] = m.group(1).strip(" :")
    attachments = []
    for block in soup.select("#leer .adjunto"):
        a = block.select_one("a.adjunto-descargar[href]")
        href = urljoin(record["url"], a["href"]) if a else block.get("data-clickable-url")
        if href and urlparse(urljoin(record["url"], href)).hostname == "fuentealbilla.sedipualba.es":
            title = block.select_one(".adjunto-titulo")
            attachments.append({"titulo": title.get_text(" ", strip=True) if title else "", "url": urljoin(record["url"], href)})
    if attachments:
        result["adjuntos"] = attachments
    return result


def read_board(board_url: str, *, session=None, timeout: int = 30, evidence_dir=None) -> BoardResult:
    """Fetch every page of the public, published-announcements archive."""
    session = session or requests.Session()
    response = session.get(board_url, timeout=timeout, headers={"User-Agent": "homes-municipio-fuentealbilla/1.0"})
    response.raise_for_status()
    first = response.text
    all_records, pages = parse_list_page(first, response.url)
    if evidence_dir:
        from pathlib import Path
        p = Path(evidence_dir); p.mkdir(parents=True, exist_ok=True)
        (p / "fuentealbilla-list-page-1.html").write_text(first, encoding="utf-8")
    truncated = False
    for index in range(1, pages):
        soup = BeautifulSoup(first, "html.parser")
        data = {x.get("name"): x.get("value", "") for x in soup.select('input[type="hidden"][name]')}
        data.update({"__EVENTTARGET": PAGE_SELECT, "__EVENTARGUMENT": "", PAGE_SELECT: str(index)})
        try:
            page = session.post(board_url, data=data, timeout=timeout, headers={"User-Agent": "homes-municipio-fuentealbilla/1.0"})
            page.raise_for_status()
            parsed, observed_pages = parse_list_page(page.text, page.url)
            if observed_pages != pages or not parsed:
                truncated = True
                break
            all_records.extend(parsed)
            if evidence_dir:
                (p / f"fuentealbilla-list-page-{index + 1}.html").write_text(page.text, encoding="utf-8")
            first = page.text
        except (requests.RequestException, ValueError):
            truncated = True
            break
    unique = {row["id"]: row for row in all_records}
    for row in unique.values():
        try:
            detail = session.get(row["url"], timeout=timeout, headers={"User-Agent": "homes-municipio-fuentealbilla/1.0"})
            detail.raise_for_status()
            row.update(parse_detail(detail.text, row))
            if evidence_dir:
                (p / f"fuentealbilla-notice-{row['documento_id']}.html").write_text(detail.text, encoding="utf-8")
        except requests.RequestException:
            truncated = True
    return BoardResult(board_url=board_url, anuncios=list(unique.values()), clicks=max(0, pages - 1), truncated=truncated)


class FuentealbillaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, evidence_dir=self.config.get("evidence_dir"))

    def backfill_proyectos(self, out_jsonl):
        raise NotImplementedError("No reliable official planning feed verified")

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl):
        raise NotImplementedError("Licences are disabled")

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)
