"""Public notice and planning sources for Cenizate."""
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

SEDE_BOARD = "https://cenizate.sedipualba.es/tablondeanuncios/default.aspx"
WEB_ARCHIVE = "https://cenizate.es/anuncios/"
SEDE_ARCHIVE = "https://cenizate.sedipualba.es/tablondeanuncios/default.aspx?pub=false"
PLANNING_SOURCES = [
    ("Plan de Delimitación de Suelo Urbano de Cenizate", "https://urbanismo.castillalamancha.es/sites/default/files/expedientes/CPUAB2010_03_16.pdf", "2010-03-16"),
    ("Modificación nº 4 del Plan de Delimitación de Suelo Urbano de Cenizate", "https://urbanismo.castillalamancha.es/sites/default/files/expedientes/cpotu_albacete_modificacion_no_4_pdsu_de_cenizate.pdf", "2023-09-28"),
]
UA = "homes-municipio-cenizate/1.0"


def _iso_dmy(text: str) -> str | None:
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", text or "")
    if not m:
        return None
    try:
        return datetime(int(m[3]), int(m[2]), int(m[1])).date().isoformat()
    except ValueError:
        return None


def parse_sede(html: str, page_url: str = SEDE_BOARD) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    found = []
    for tr in soup.select("table.gridview tr"):
        cells = tr.find_all("td", recursive=False)
        if len(cells) < 3:
            continue
        a = cells[0].select_one('a[href*="anuncio.aspx?id="]')
        if not a:
            continue
        title = cells[-1].get_text(" ", strip=True)
        dates = cells[1].get_text(" ", strip=True).split("-")
        url = urljoin(page_url, a["href"])
        match = re.search(r"[?&]id=(\d+)", url)
        ident = match.group(1) if match else url
        found.append({"id": "sedipualba-cenizate-" + ident, "fuente": "sedipualba_cenizate",
                      "sede": "cenizate.sedipualba.es", "documento_id": ident, "url": url,
                      "source_url": page_url, "titulo": title,
                      "fecha_publicacion": _iso_dmy(dates[0]) if dates else None,
                      "fecha_fin": _iso_dmy(dates[-1]) if len(dates) > 1 else None})
    return found


def parse_web_archive(html: str, page_url: str = WEB_ARCHIVE) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for row in soup.select("main table tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        if len(cells) < 2:
            continue
        a = cells[0].select_one("a[href]")
        if not a:
            continue
        title = a.get_text(" ", strip=True)
        url = urljoin(page_url, a["href"])
        if url.startswith("http://cenizate.es/"):
            url = "https://" + url[len("http://"):]
        date = _iso_dmy(cells[1].get_text(" ", strip=True).replace("-", "/"))
        key = hashlib.sha256(url.encode()).hexdigest()[:20]
        out.append({"id": "cenizate-web-" + key, "fuente": "cenizate_web_archive", "url": url,
                    "source_url": page_url, "titulo": title, "fecha_publicacion": date})
    return out


def _next_page(soup: BeautifulSoup, current_url: str) -> str | None:
    a = soup.select_one('a[rel="next"][href]') or soup.select_one(".pagination a.next[href], a.next.page-numbers[href]")
    return urljoin(current_url, a["href"]) if a else None


def _get(session: requests.Session, url: str) -> str:
    response = session.get(url, timeout=35, headers={"User-Agent": UA})
    response.raise_for_status()
    if urlparse(response.url).hostname not in {urlparse(url).hostname, "www.cenizate.es"}:
        raise ValueError(f"Unexpected source redirect: {response.url}")
    return response.text


def _details(session: requests.Session, row: dict) -> dict:
    html = _get(session, row["url"])
    soup = BeautifulSoup(html, "html.parser")
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    seal = re.search(r"Sello de tiempo\s*(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    documents = [{"titulo": a.get_text(" ", strip=True) or "Documento", "url": urljoin(row["url"], a["href"])}
                 for a in soup.select('a[href*="documento.aspx"]')]
    result = {**row, "descripcion": text[:4000], "adjuntos": documents}
    if seal:
        result["fecha_publicacion"] = _iso_dmy(seal.group(1))
    return result


def _web_detail(session: requests.Session, row: dict) -> dict:
    html = _get(session, row["url"])
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("main") or soup
    description = re.sub(r"\s+", " ", main.get_text(" ", strip=True))
    files = []
    for a in main.select("a[href]"):
        href = urljoin(row["url"], a["href"])
        if re.search(r"\.(?:pdf|docx?|xlsx?|odt|zip)(?:$|\?)", href, re.I):
            files.append({"titulo": a.get_text(" ", strip=True) or "Documento", "url": href})
    return {**row, "descripcion": description[:4000], "adjuntos": files}


def collect_notices(session: requests.Session, first_board: str, first_archive: str,
                    first_sede_archive: str | None = None) -> tuple[list[dict], int, bool]:
    rows: dict[str, dict] = {}
    pages = 0
    truncated = False
    # Sede list is an unpaged complete list (all visible rows are rendered in its table).
    for row in parse_sede(first_board):
        rows.setdefault(row["id"], row)
    pages += 1
    # Sedipualba's public archive endpoint exposes expired notices separately.
    # Preserve it alongside the live tablón; its records share stable announcement IDs.
    if first_sede_archive is not None:
        for row in parse_sede(first_sede_archive, SEDE_ARCHIVE):
            rows.setdefault(row["id"], row)
        pages += 1
    # Official town-site archive supports ordinary rel=next pagination if enabled.
    url, html = WEB_ARCHIVE, first_archive
    seen = set()
    while url and url not in seen and pages < 100:
        seen.add(url)
        for row in parse_web_archive(html, url):
            rows.setdefault(row["id"], row)
        pages += 1
        next_url = _next_page(BeautifulSoup(html, "html.parser"), url)
        if next_url:
            if urlparse(next_url).hostname not in {"cenizate.es", "www.cenizate.es"}:
                truncated = True
                break
            url = next_url
            try:
                html = _get(session, url)
            except Exception:
                truncated = True
                break
        else:
            url = ""
    if (url and url in seen) or pages >= 100:
        truncated = True
    # This public historical view rendered exactly 30 entries and no next-page
    # control in the verified response, so retain its records and flag the cap.
    archived = parse_sede(first_sede_archive or "", SEDE_ARCHIVE)
    if first_sede_archive is not None and len(archived) >= 30:
        truncated = True
    # Enrich items with the full published description and document links. A failed
    # detail page is a coverage gap, not a reason to discard the list entry.
    result = []
    for row in rows.values():
        if row["fuente"] == "sedipualba_cenizate":
            try:
                row = _details(session, row)
            except Exception:
                truncated = True
        elif session is not None:
            try:
                row = _web_detail(session, row)
            except Exception:
                truncated = True
        result.append(row)
    return result, pages, truncated


class CenizateAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        board = _get(session, board_url)
        archive = _get(session, WEB_ARCHIVE)
        sede_archive = _get(session, SEDE_ARCHIVE)
        records, pages, truncated = collect_notices(session, board, archive, sede_archive)
        return BoardResult(board_url=board_url, anuncios=records, clicks=max(0, pages - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        rows = []
        for title, url, date in PLANNING_SOURCES:
            key = "cenizate-plan-" + hashlib.sha256(url.encode()).hexdigest()[:20]
            rows.append({"id": key, "municipio": "Cenizate", "codigo_ine": "02026", "titulo": title,
                         "tipo": "planeamiento urbanístico", "url": url, "fecha_acuerdo": date,
                         "source": "Junta de Comunidades de Castilla-La Mancha", "publication_ready": False,
                         "geometry_status": "unavailable"})
        path = Path(out_jsonl); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        path = Path(out_jsonl); path.parent.mkdir(parents=True, exist_ok=True); path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public municipal licence feed"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
