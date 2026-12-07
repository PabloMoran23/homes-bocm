"""Read El Bonillo's public Sedipualb@ notice board and POM page."""
from __future__ import annotations

import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://elbonillo.sedipualba.es/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
RSS = "https://elbonillo.sedipualba.es/tablondeanuncios/tablon_rss.aspx"
POM_PAGE = "https://elbonillo.sedipualba.es/segex/documentoexpediente.aspx?abrir=True&id=6086148"
HOST = "elbonillo.sedipualba.es"
USER_AGENT = "homes-municipio-el-bonillo/1.0"
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso(value: str) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _case_number(title: str) -> str | None:
    match = re.search(
        r"\bExp(?:ediente)?\s*(?:municipal\s*)?(?:núm(?:ero)?\.?\s*)?[:.]?\s*([A-Z0-9][A-Z0-9./-]+)",
        title,
        re.I,
    )
    return match.group(1).rstrip(".") if match else None


def parse_listing(html: str, list_url: str, *, archive: bool) -> tuple[list[dict], list[str]]:
    """Parse one Sedipualb@ listing response and return rows and page choices."""
    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one("table.gridview")
    if table is None:
        raise ValueError(f"No se encontró el listado oficial: {list_url}")
    rows = []
    for tr in table.select("tr"):
        link = tr.select_one('a[href*="anuncio.aspx?id="]')
        cells = tr.find_all("td", recursive=False)
        if link is None or len(cells) < 3:
            continue
        detail_url = urljoin(list_url, link.get("href", ""))
        parsed = urlparse(detail_url)
        if parsed.scheme != "https" or parsed.netloc.lower() != HOST:
            continue
        notice_id = re.search(r"(?:^|&)id=(\d+)", parsed.query)
        if not notice_id:
            continue
        date_text = " ".join(cells[1].get_text(" ", strip=True).split())
        dates = _DATE.findall(date_text)
        start = _iso("/".join(dates[0])) if dates else None
        end = _iso("/".join(dates[1])) if len(dates) > 1 else None
        title = " ".join(cells[2].get_text(" ", strip=True).split())
        if not title:
            continue
        rows.append({
            "id": f"sedipualba-elbonillo-{notice_id.group(1)}",
            "fuente": "sedipualba",
            "sede": HOST,
            "documento_id": notice_id.group(1),
            "url": detail_url,
            "url_listado": list_url,
            "titulo": title,
            "expediente": _case_number(title),
            "fecha_inicio_exposicion": start,
            "fecha_fin": end,
            "estado_listado": "retirado" if archive else "expuesto",
        })
    selector = soup.select_one('select[name$="ddlPaginaAnuncios"]')
    pages = [option.get("value", "") for option in selector.select("option")] if selector else []
    return rows, pages


def _detail_metadata(session: requests.Session, record: dict, evidence_dir: Path | None) -> None:
    response = session.get(record["url"], timeout=45)
    response.raise_for_status()
    if urlparse(response.url).netloc.lower() != HOST:
        raise ValueError(f"Redirección externa inesperada: {response.url}")
    soup = BeautifulSoup(response.text, "html.parser")
    text = " ".join(soup.get_text(" ", strip=True).split())
    code = record["documento_id"]
    if evidence_dir:
        path = evidence_dir / "anuncios" / "details" / f"{code}.html"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(response.text, encoding="utf-8")
    links = []
    for anchor in soup.select('a[href*="documento.aspx"]'):
        href = urljoin(response.url, anchor.get("href", ""))
        if urlparse(href).netloc.lower() != HOST:
            continue
        img = anchor.select_one("img[alt]")
        container = anchor.find_parent(class_="adjunto")
        name = container.select_one(".adjunto-titulo") if container else None
        attachment_title = " ".join(name.get_text(" ", strip=True).split()) if name else ""
        if not attachment_title:
            attachment_title = " ".join(anchor.get_text(" ", strip=True).split())
        if not attachment_title and img:
            attachment_title = " ".join(img.get("alt", "").split())
        links.append({"titulo": attachment_title or "Documento del anuncio", "url": href})
    record["adjuntos"] = links
    # Sedipualb@ prints the verified posting date separately from the exposed interval.
    stamp = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if stamp:
        record["fecha_publicacion"] = _iso(stamp.group(1))
    record["fecha_sello_publicacion"] = _iso(stamp.group(1)) if stamp else None
    record["texto_detalle"] = text[:4000]


def _capture_list(session: requests.Session, list_url: str, *, archive: bool, delay_s: float,
                  evidence_dir: Path | None) -> tuple[list[dict], int, bool]:
    response = session.get(list_url, timeout=45)
    response.raise_for_status()
    if urlparse(response.url).netloc.lower() != HOST:
        raise ValueError(f"Redirección externa inesperada: {response.url}")
    all_rows, choices = parse_listing(response.text, response.url, archive=archive)
    if evidence_dir:
        folder = evidence_dir / "anuncios" / ("archive" if archive else "current")
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "page-001.html").write_text(response.text, encoding="utf-8")
    expected = len(choices)
    visited = 1
    # Keep pub=false on archive postbacks: without it Sedipualb@ silently
    # switches to the active list, which has a different page count.
    form = list_url
    seen_page_ids = {frozenset(row["documento_id"] for row in all_rows)}
    for index in range(1, expected):
        soup = BeautifulSoup(response.text, "html.parser")
        form_tag = soup.select_one("form")
        if form_tag is None:
            return all_rows, visited, True
        payload = {item.get("name"): item.get("value", "") for item in form_tag.select('input[type="hidden"][name]')}
        select = soup.select_one('select[name$="ddlPaginaAnuncios"]')
        if select is None:
            return all_rows, visited, True
        select_name = select.get("name", "")
        payload["__EVENTTARGET"] = select_name
        payload["__EVENTARGUMENT"] = ""
        payload[select_name] = choices[index]
        if delay_s:
            time.sleep(delay_s)
        response = session.post(form, data=payload, timeout=45)
        response.raise_for_status()
        if urlparse(response.url).netloc.lower() != HOST:
            return all_rows, visited, True
        page_rows, next_choices = parse_listing(response.text, response.url, archive=archive)
        visited += 1
        if evidence_dir:
            folder = evidence_dir / "anuncios" / ("archive" if archive else "current")
            (folder / f"page-{visited:03d}.html").write_text(response.text, encoding="utf-8")
        page_ids = frozenset(row["documento_id"] for row in page_rows)
        if not page_rows or page_ids in seen_page_ids or len(next_choices) != expected:
            return all_rows + page_rows, visited, True
        seen_page_ids.add(page_ids)
        all_rows.extend(page_rows)
        choices = next_choices
    return all_rows, visited, visited != expected


def _capture_rss(session: requests.Session, evidence_dir: Path | None) -> list[dict]:
    response = session.get(RSS, timeout=45)
    response.raise_for_status()
    if urlparse(response.url).netloc.lower() != HOST:
        raise ValueError(f"Redirección externa inesperada: {response.url}")
    if evidence_dir:
        target = evidence_dir / "anuncios" / "rss.xml"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(response.content)
    root = ElementTree.fromstring(response.content)
    rows = []
    for item in root.findall(".//item"):
        url = (item.findtext("link") or "").strip()
        parsed = urlparse(url)
        notice_id = re.search(r"(?:^|&)id=(\d+)", parsed.query)
        if parsed.scheme != "https" or parsed.netloc.lower() != HOST or not notice_id:
            continue
        published = item.findtext("pubDate")
        try:
            date = parsedate_to_datetime(published).date().isoformat() if published else None
        except (TypeError, ValueError, OverflowError):
            date = None
        rows.append({
            "id": f"sedipualba-elbonillo-{notice_id.group(1)}",
            "fuente": "sedipualba",
            "sede": HOST,
            "documento_id": notice_id.group(1),
            "url": url,
            "url_listado": RSS,
            "titulo": (item.findtext("title") or "").strip(),
            "fecha_publicacion": date,
            "estado_listado": "expuesto",
        })
    return rows


class ElBonilloAyuntamientoAdapter(AyuntamientoAdapter):
    """Full current and retired announcement lists from the municipal e-board."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).netloc.lower() != HOST:
            raise ValueError(f"Tablón no oficial de El Bonillo: {board_url}")
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        evidence_dir = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None
        current, current_pages, current_gap = _capture_list(
            session, board_url, archive=False, delay_s=float(self.config.get("request_delay_s", 0.15)), evidence_dir=evidence_dir)
        archive, archive_pages, archive_gap = _capture_list(
            session, ARCHIVE, archive=True, delay_s=float(self.config.get("request_delay_s", 0.15)), evidence_dir=evidence_dir)
        records = {row["id"]: row for row in current}
        for row in archive:
            records.setdefault(row["id"], row)
        rss_gap = False
        try:
            for row in _capture_rss(session, evidence_dir):
                records.setdefault(row["id"], row)
        except (requests.RequestException, ValueError, ElementTree.ParseError):
            rss_gap = True
        detail_gap = False
        ordered_records = list(records.values())
        with ThreadPoolExecutor(max_workers=4) as pool:
            future_records = {pool.submit(_detail_metadata, session, record, evidence_dir): record for record in ordered_records}
            for future in as_completed(future_records):
                record = future_records[future]
                try:
                    future.result()
                except (requests.RequestException, ValueError):
                    detail_gap = True
                    record["adjuntos"] = []
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=max(0, current_pages - 1) + max(0, archive_pages - 1),
            truncated=current_gap or archive_gap or rss_gap or detail_gap,
        )

    def _write_projects(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": f"No reliable planning feed; official POM document only: {POM_PAGE}"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se verificó un registro público de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
