"""Public Sedipualb@ municipal notice board for Vegadeo."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://vegadeo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/"
HOST = "vegadeo.sedelectronica.e-ayuntamiento.es"
MUNICIPAL_AREA = "12"
USER_AGENT = "homes-municipio-vegadeo/1.0 (public notice capture)"


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_list(html: str, page_url: str) -> tuple[list[dict], int, dict[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    select = soup.select_one("select[name$='$ddlPaginaAnuncios']")
    pages = [int(o.get("value", "0")) for o in select.select("option")] if select else []
    count = max(pages, default=0) + 1
    records = []
    for row in soup.select("tr.clickable"):
        link = row.select_one("a[href*='anuncio.aspx?id=']")
        cells = row.find_all("td", recursive=False)
        if not link or len(cells) < 3:
            continue
        detail_url = urljoin(page_url, link["href"])
        if urlparse(detail_url).hostname != HOST:
            continue
        notice_id = re.search(r"[?&]id=(\d+)", detail_url)
        if not notice_id:
            continue
        dates = re.findall(r"\d{2}/\d{2}/\d{4}", cells[1].get_text(" ", strip=True))
        title = cells[2].get_text(" ", strip=True)
        records.append({
            "id": "vegadeo-sedipualba-" + notice_id.group(1),
            "fuente": "sedipualba-vegadeo",
            "sede": HOST,
            "documento_id": notice_id.group(1),
            "url": detail_url,
            "url_listado": page_url,
            "titulo": title,
            "fecha_publicacion": _iso(dates[0]) if dates else None,
            "fecha_fin": _iso(dates[1]) if len(dates) > 1 else None,
        })
    hidden = {i.get("name"): i.get("value", "") for i in soup.select("input[type=hidden][name]")}
    return records, count, hidden


def _detail(session: requests.Session, rec: dict) -> dict:
    response = session.get(rec["url"], timeout=30)
    response.raise_for_status()
    if urlparse(response.url).hostname != HOST:
        raise ValueError("unexpected notice detail redirect")
    soup = BeautifulSoup(response.text, "html.parser")
    text = soup.get_text(" ", strip=True)
    heading = soup.select_one("h2, .tituloAnuncio")
    if heading and heading.get_text(" ", strip=True):
        rec["titulo"] = heading.get_text(" ", strip=True)
    m = re.search(r"Código de anuncio:\s*(\d+)", text, re.I)
    if m and m.group(1) != rec["documento_id"]:
        raise ValueError("notice identifier mismatch")
    published = re.search(r"Sello de tiempo\s+(\d{2}/\d{2}/\d{4})", text, re.I)
    if published:
        rec["fecha_publicacion"] = _iso(published.group(1))
    attachments = []
    for a in soup.select("a[href]"):
        href = urljoin(rec["url"], a["href"])
        if urlparse(href).hostname == HOST and any(k in href.lower() for k in ("document", "fichero", "descarga", "archivo")):
            title = a.get_text(" ", strip=True) or None
            container = a.find_parent(class_=re.compile("adjunto"))
            if container:
                title = container.get_text(" ", strip=True) or title
            attachments.append({"titulo": title, "url": href})
    if attachments:
        rec["adjuntos"] = attachments
    # Details identify the municipal authority explicitly; retain the published body where present.
    if "AYUNTAMIENTO DE VEGADEO" not in text.upper():
        raise ValueError("detail page does not identify Ayuntamiento de Vegadeo")
    return rec


def read_board(board_url: str, session: requests.Session | None = None) -> BoardResult:
    session = session or requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    if urlparse(board_url).hostname != HOST:
        raise ValueError("board_url must use the official Vegadeo Sedipualb@ host")
    response = session.get(board_url, timeout=30)
    response.raise_for_status()
    if urlparse(response.url).hostname != HOST:
        raise ValueError("unexpected board redirect")
    soup = BeautifulSoup(response.text, "html.parser")
    area = soup.select_one("select[name$='$ddlArea']")
    if not area or MUNICIPAL_AREA not in {o.get("value") for o in area.select("option")}:
        raise ValueError("municipal area selector missing")
    form = soup.select_one("form#aspnetForm")
    if not form:
        raise ValueError("board WebForms form missing")
    post_url = urljoin(response.url, form.get("action") or response.url)
    by_id: dict[str, dict] = {}
    page_visits = 0
    truncated = False

    def collect_pages(html: str, page_url: str, hidden: dict[str, str], year: str | None = None) -> None:
        nonlocal page_visits, truncated
        form = BeautifulSoup(html, "html.parser").select_one("form#aspnetForm")
        action = form.get("action") if form else None
        action_url = urljoin(page_url, action or page_url)
        # Sedipualb's relative form action drops pub=false unless carried explicitly.
        if "pub=false" in page_url and "pub=false" not in action_url:
            action_url += "?pub=false"
        # A fresh page 0 applies both municipal area and (for archive) year;
        # only this filtered response tells us the actual page count.
        page = 0
        count = 1
        while page < count:
            data = dict(hidden)
            data.update({"__EVENTTARGET": "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios",
                         "__EVENTARGUMENT": "", "ctl00$ctl00$cphM$cph$ddlArea": MUNICIPAL_AREA,
                         "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios": str(page)})
            if year is not None:
                data["ctl00$ctl00$cphM$cph$ddlAño"] = year
            page_response = session.post(action_url, data=data, timeout=30)
            page_visits += 1
            page_response.raise_for_status()
            if urlparse(page_response.url).hostname != HOST:
                raise ValueError("unexpected board pagination redirect")
            rows, _, new_hidden = parse_list(page_response.text, page_response.url)
            if page == 0:
                _, count, _ = parse_list(page_response.text, page_response.url)
            if not rows:
                truncated = True
                return
            for rec in rows:
                by_id.setdefault(rec["id"], rec)
            hidden = new_hidden
            page += 1

    # Current notices.
    _, _, hidden = parse_list(response.text, response.url)
    collect_pages(response.text, response.url, hidden)

    # Expired notices are exposed through the official publication-certificate archive.
    archive_url = urljoin(board_url, "default.aspx?pub=false")
    archived = session.get(archive_url, timeout=30)
    archived.raise_for_status()
    if urlparse(archived.url).hostname != HOST:
        raise ValueError("unexpected archive redirect")
    archive_soup = BeautifulSoup(archived.text, "html.parser")
    year_select = archive_soup.select_one("select[name$='$ddlAño']")
    if not year_select:
        truncated = True
    else:
        years = [o.get("value", "") for o in year_select.select("option") if o.get("value")]
        _, _, archive_hidden = parse_list(archived.text, archived.url)
        for year in years:
            collect_pages(archived.text, archived.url, archive_hidden, year)
            # Each postback returns fresh ASP.NET state; page traversal for that year
            # is handled in collect_pages, while the next year starts from archive GET state.
    out = []
    try:
        for rec in by_id.values():
            out.append(_detail(session, rec))
    except (requests.RequestException, ValueError):
        return BoardResult(board_url, out + list(by_id.values())[len(out):], page_visits, True)
    return BoardResult(board_url, out, page_visits, truncated)


class VegadeoAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _empty(path: Path):
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning publication feed identified"}

    def backfill_proyectos(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_proyectos(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)
    def backfill_licencias(self, out_jsonl: Path): return self._empty(out_jsonl)
    def update_licencias(self, out_jsonl: Path, state_path: Path): return self._empty(out_jsonl)
