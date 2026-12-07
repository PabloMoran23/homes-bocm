"""Godella Sedipualb@ public notice board and municipal planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sede.godella.es/tablondeanuncios/default.aspx"
RSS = "https://sede.godella.es/tablondeanuncios/tablon_rss.aspx"
DETAILS = "https://sede.godella.es/tablondeanuncios/anuncio.aspx"
LEGACY_ARCHIVE = "https://www.godella.es/es/transparencia/tablon-edictos"
PLANNING = "https://www.godella.es/es/content/pgou"
RESEARCH_HEADERS = {"User-Agent": "homes-municipio-godella/1.0 (public read-only capture)"}
_DATE_RANGE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\s*-\s*(\d{1,2})/(\d{1,2})/(\d{4}))?")


def _iso(day: str, month: str, year: str) -> str | None:
    try:
        return datetime(int(year), int(month), int(day)).date().isoformat()
    except ValueError:
        return None


def _date_fields(value: str) -> tuple[str | None, str | None]:
    match = _DATE_RANGE.search(value)
    if not match:
        return None, None
    published = _iso(*match.group(1, 2, 3))
    end = _iso(*match.group(4, 5, 6)) if match.group(4) else None
    return published, end


def parse_notice_page(page: str, board_url: str = BOARD) -> tuple[list[dict[str, Any]], list[tuple[str, str]], dict[str, str]]:
    """Return all rows, selector values, and ASP.NET form fields from one board page."""
    soup = BeautifulSoup(page, "html.parser")
    form = soup.select_one("form#aspnetForm")
    if not form:
        raise ValueError("Godella published notice list form is missing")
    selector = soup.select_one('select[name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"]')
    pages = [(o.get("value", ""), o.get_text(" ", strip=True)) for o in selector.select("option")] if selector else []
    fields = {i["name"]: i.get("value", "") for i in form.select("input[name]")}
    rows = []
    table = soup.select_one("table")
    if table:
        for tr in table.select("tr"):
            a = tr.select_one('a[href*="anuncio.aspx?id="]')
            cells = tr.find_all("td", recursive=False)
            if not a or len(cells) < 3:
                continue
            title = cells[-1].get_text(" ", strip=True)
            record_url = urljoin(board_url, a["href"])
            identity = re.search(r"[?&]id=(\d+)", record_url)
            if not title or not identity:
                continue
            published, end = _date_fields(cells[1].get_text(" ", strip=True))
            rows.append({
                "id": f"godella-sedipualba-{identity.group(1)}",
                "fuente": "sedipualba",
                "sede": "sede.godella.es",
                "documento_id": identity.group(1),
                "url": record_url,
                "titulo": title,
                "fecha_publicacion": published,
                "fecha_fin": end,
            })
    return rows, pages, fields


def parse_rss(xml: str) -> list[dict[str, Any]]:
    root = ElementTree.fromstring(xml)
    rows = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        date_text = (item.findtext("pubDate") or "").strip()
        match = re.search(r"[?&]id=(\d+)", url)
        if not title or not match or urlparse(url).hostname != "sede.godella.es":
            continue
        published = None
        if date_text:
            try:
                from email.utils import parsedate_to_datetime
                published = parsedate_to_datetime(date_text).date().isoformat()
            except (TypeError, ValueError, OverflowError):
                pass
        rows.append({"id": f"godella-sedipualba-{match.group(1)}", "fuente": "sedipualba",
                     "sede": "sede.godella.es", "documento_id": match.group(1), "url": url,
                     "titulo": title, "fecha_publicacion": published})
    return rows


def enrich_notice(record: dict[str, Any], html: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    title = soup.select_one("h2")
    if title and title.get_text(" ", strip=True):
        record["titulo"] = title.get_text(" ", strip=True)
    start = re.search(r"Expuesto actualmente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if start:
        record["fecha_publicacion"], _ = _date_fields(start.group(1))
    docs = []
    for a in soup.select('a[href*="documento.aspx"]'):
        url = urljoin(record["url"], a["href"])
        if urlparse(url).hostname == "sede.godella.es":
            parent = a.find_parent(class_="adjunto")
            doc_title = parent.get_text(" ", strip=True) if parent else a.get_text(" ", strip=True)
            docs.append({"titulo": doc_title, "url": url})
    if docs:
        record["adjuntos"] = docs
    docline = re.search(r"Documentos del anuncio\s+(.+?)(?:\s+Sello de tiempo|\s+AJUNTAMENT DE GODELLA)", text, re.I)
    if docline:
        record["descripcion"] = docline.group(1).strip()
    # The detail page exposes a publication timestamp; it is retained as source metadata.
    seal = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4}\s+\d{1,2}:\d{2})", text, re.I)
    if seal:
        record["sello_tiempo"] = seal.group(1)
    return record


def parse_planning_inventory(html: str, source_url: str = PLANNING) -> list[dict[str, Any]]:
    """Extract the named instruments in Godella's official vigente PGOU page."""
    soup = BeautifulSoup(html, "html.parser")
    heading = next((h for h in soup.select("h1,h2,h3") if "pgou" in h.get_text(" ", strip=True).lower()), None)
    if not heading:
        raise ValueError("Godella official PGOU page has no planning heading")
    records: dict[str, dict[str, Any]] = {}
    for a in soup.select("a[href]"):
        title = a.get_text(" ", strip=True)
        if not re.match(r"^(?:\d{4}\s+(?:Pla general|Modificaci[oó]n|Correcci[oó]n)|Anuncio BOP n\.\s*18 de 27-1-2022|Documentaci[oó]n T[eé]cnica: Memoria y Planos)", title, re.I):
            continue
        target = urljoin(source_url, a["href"])
        if urlparse(target).hostname not in {"www.godella.es", "bop.dival.es", "dogv.gva.es"}:
            continue
        key = "godella-plan-" + hashlib.sha256(target.encode()).hexdigest()[:16]
        records.setdefault(key, {"id": key, "municipio": "Godella", "codigo_ine": "46135",
            "titulo": title, "tipo": "planeamiento_urbanistico", "url": source_url,
            "url_documento": target, "source": "ayuntamiento", "origen": "inventario_pgou_vigente",
            "fecha": None, "fecha_publicacion": None, "lat": None, "lon": None, "geometry": None,
            "publication_ready": False, "geometry_status": "No se publica geometría vinculada al instrumento."})
    if not records:
        raise ValueError("Godella PGOU page exposes no named planning instruments")
    return list(records.values())


class GodellaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sede.godella.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update(RESEARCH_HEADERS)
        notices: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        visited: set[str] = set()
        try:
            response = session.get(board_url, timeout=18)
            response.raise_for_status()
            page = response.text
            rows, pages, fields = parse_notice_page(page, board_url)
            if not pages:
                raise ValueError("Godella notice board exposes no page selector")
            for row in rows:
                notices.setdefault(row["id"], row)
            visited.add("0")
            # ASP.NET Web Forms paging is a postback. Reuse each response's viewstate.
            for value, _label in pages[1:]:
                post_data = dict(fields)
                post_data["__EVENTTARGET"] = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
                post_data["__EVENTARGUMENT"] = ""
                post_data["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"] = value
                page_response = session.post(board_url, data=post_data, timeout=18)
                page_response.raise_for_status()
                clicks += 1
                page_rows, next_pages, next_fields = parse_notice_page(page_response.text, board_url)
                ids = {row["id"] for row in page_rows}
                if not page_rows or ids.issubset(notices):
                    truncated = True
                    break
                for row in page_rows:
                    notices.setdefault(row["id"], row)
                visited.add(value)
                fields = next_fields
                if len(next_pages) != len(pages):
                    truncated = True
                    break
            if len(visited) != len(pages):
                truncated = True
        except Exception:
            if not notices:
                raise
            truncated = True

        # Official RSS complements the board. It normally overlaps the newest rows.
        try:
            rss_response = session.get(RSS, timeout=18)
            rss_response.raise_for_status()
            for row in parse_rss(rss_response.text):
                notices.setdefault(row["id"], row)
        except Exception:
            truncated = True

        # The municipality points to this older public archive, but the live host
        # can time out independently of the Sedipualb@ board.
        try:
            archive_response = session.get(LEGACY_ARCHIVE, timeout=8)
            archive_response.raise_for_status()
            archive_soup = BeautifulSoup(archive_response.text, "html.parser")
            archive_rows = archive_soup.select('a[href]')
            # The legacy page links archive edicts as municipal PDF files. These
            # are part of the authority's own historical board, not the general BOP.
            for a in archive_rows:
                url = urljoin(LEGACY_ARCHIVE, a["href"])
                title = a.get_text(" ", strip=True)
                parsed_url = urlparse(url)
                if parsed_url.hostname != "www.godella.es" or not title:
                    continue
                if "/files/Edictes/" not in parsed_url.path and not re.search(r"[?&]id=\d+", url):
                    continue
                identity = hashlib.sha256(url.encode()).hexdigest()[:20]
                match = re.search(r"[?&]id=(\d+)", url)
                archived = {"id": f"godella-archivo-{identity}", "fuente": "godella_edictos_archivo",
                            "documento_id": match.group(1) if match else identity, "url": url, "titulo": title}
                publication, _end = _date_fields(title)
                if publication:
                    archived["fecha_publicacion"] = publication
                notices.setdefault(archived["id"], archived)
        except Exception:
            truncated = True

        # Details supply available attachment links and the board's original dates.
        for row in list(notices.values()):
            if not row["url"].startswith(DETAILS):
                continue
            try:
                detail = session.get(row["url"], timeout=18)
                detail.raise_for_status()
                enrich_notice(row, detail.text)
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING, headers=RESEARCH_HEADERS, timeout=25)
        response.raise_for_status()
        rows = parse_planning_inventory(response.text, response.url)
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
