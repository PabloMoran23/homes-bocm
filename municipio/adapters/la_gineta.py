"""Lectura pública del tablón electrónico Sedipualb@ de La Gineta."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

from municipio.gestiona_board import BoardResult

BOARD = "https://lagineta.sedipualba.es/tablondeanuncios/default.aspx"
_DATE_RANGE = re.compile(r"(\d{1,2}/\d{1,2}/\d{4})\s*-\s*(\d{1,2}/\d{1,2}/\d{4})")


def _iso(value: str) -> str | None:
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except (ValueError, TypeError):
        return None


def _page_rows(page: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for link in soup.select("a.seleccionar-enlace[href]"):
        title = link.get_text(" ", strip=True)
        if not title:
            image = link.select_one("img[alt]")
            title = image.get("alt", "") if image else ""
        if not title:
            continue
        row = link.find_parent("tr")
        cells = row.find_all("td") if row else []
        date_text = " ".join(c.get_text(" ", strip=True) for c in cells)
        dm = _DATE_RANGE.search(date_text)
        target = urljoin(page_url, link["href"])
        if urlparse(target).hostname != urlparse(BOARD).hostname:
            continue
        doc_id = (re.search(r"[?&]id=(\d+)", target) or [None, None])[1]
        stable = doc_id or target
        rows.append({
            "id": "sedipualba-la-gineta-" + hashlib.sha256(stable.encode()).hexdigest()[:20],
            "fuente": "sedipualba", "sede": "lagineta.sedipualba.es",
            "documento_id": doc_id, "url": target, "titulo": title.strip(),
            "fecha_publicacion": _iso(dm.group(1)) if dm else None,
            "fecha_fin": _iso(dm.group(2)) if dm else None,
        })
    return rows


def parse_notice_detail(page: str, url: str) -> dict:
    soup = BeautifulSoup(page, "html.parser")
    text = soup.get_text(" ", strip=True)
    details = {}
    heading = soup.select_one("h1, h2, h3")
    if heading and heading.get_text(" ", strip=True) not in {"Tablón de anuncios", "Anuncios publicados"}:
        details["titulo"] = heading.get_text(" ", strip=True)
    exposed = re.search(r"Expuesto actualmente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if exposed:
        details["fecha_publicacion"] = _iso(exposed.group(1))
    files = []
    for a in soup.select("a[href]"):
        href = urljoin(url, a["href"])
        if urlparse(href).hostname == urlparse(BOARD).hostname and re.search(r"\.(pdf|docx?|xlsx?|odt)(?:$|\?)", href, re.I):
            files.append({"titulo": a.get_text(" ", strip=True) or a.get("title") or href, "url": href})
    if files:
        details["adjuntos"] = files
    code = re.search(r"Código de anuncio:\s*(\d+)", text, re.I)
    if code:
        details["expediente"] = code.group(1)
    return details


class LaGinetaAyuntamientoAdapter:
    def __init__(self, slug="la-gineta", config=None, base_url=""):
        self.slug, self.config, self.base_url = slug, config or {}, base_url or BOARD

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-la-gineta/1.0"}
        first = session.get(board_url, timeout=30, headers=headers)
        first.raise_for_status()
        if urlparse(first.url).hostname != urlparse(BOARD).hostname:
            raise ValueError("Unexpected notice board redirect")
        soup = BeautifulSoup(first.text, "html.parser")
        selector = soup.select_one("select[name$='ddlPaginaAnuncios']")
        pages = [o.get("value") for o in selector.select("option")] if selector else []
        page_results = [(first.url, first.text)]
        truncated = not bool(selector and pages)
        for value in pages[1:]:
            form = selector.find_parent("form")
            data = {x.get("name"): x.get("value", "") for x in form.select("input[name]")} if form else {}
            data.update({"__EVENTTARGET": selector.get("name", ""), "__EVENTARGUMENT": "",
                         selector.get("name", ""): value})
            response = session.post(first.url, data=data, timeout=30, headers=headers)
            response.raise_for_status()
            page_soup = BeautifulSoup(response.text, "html.parser")
            selected = page_soup.select_one("select[name$='ddlPaginaAnuncios'] option[selected]")
            if not selected or selected.get("value") != value:
                truncated = True
                break
            page_results.append((response.url, response.text))
        records = {}
        for page_url, content in page_results:
            for record in _page_rows(content, page_url):
                records.setdefault(record["id"], record)
        if not records:
            raise ValueError("The official notice board returned no verifiable notices")
        for record in records.values():
            try:
                detail = session.get(record["url"], timeout=30, headers=headers)
                detail.raise_for_status()
                record.update({k: v for k, v in parse_notice_detail(detail.text, detail.url).items()
                               if not record.get(k)})
            except requests.RequestException:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()),
                           clicks=max(0, len(page_results)-1), truncated=truncated)

    def backfill_licencias(self, out_jsonl): return {"count": 0, "disabled": True}
    def update_licencias(self, out_jsonl, state_path): return self.backfill_licencias(out_jsonl)
    def backfill_proyectos(self, out_jsonl): return {"count": 0, "disabled": True}
    def update_proyectos(self, out_jsonl, state_path): return self.backfill_proyectos(out_jsonl)
