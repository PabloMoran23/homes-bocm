"""Public notice-board reader for the Allo municipal electronic seat."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://allo.sedipualba.es/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
BASE_HOST = "allo.sedipualba.es"
USER_AGENT = "homes-municipio-allo-anuncios/1.0"
SIUN_BASE = "https://administracionelectronica.navarra.es/SIUN_Consulta/"
SIUN_QUERY = SIUN_BASE + "api/Instrumentos/PG/default/false/"
SIUN_MUNICIPIO_ID = 12
PAGE_FIELD = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
_DATE_RANGE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})\s*-\s*(\d{1,2})/(\d{1,2})/(\d{4})")
_DATE_STAMP = re.compile(r"Sello de tiempo\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*(\d{1,2}:\d{2})?", re.I)


def _iso(day: str, month: str, year: str) -> str | None:
    try:
        return datetime(int(year), int(month), int(day)).date().isoformat()
    except ValueError:
        return None


def _dates(value: str) -> tuple[str | None, str | None]:
    match = _DATE_RANGE.search(value)
    if not match:
        return None, None
    a, b, c, d, e, f = match.groups()
    return _iso(a, b, c), _iso(d, e, f)


def parse_notice_list(document: str, list_url: str) -> tuple[list[dict[str, Any]], int]:
    """Parse one official list page; return notices and its page count."""
    soup = BeautifulSoup(document, "html.parser")
    rows: list[dict[str, Any]] = []
    for row in soup.select("table.gridview tr.clickable"):
        link = row.select_one('a[href*="/tablondeanuncios/anuncio.aspx"]')
        if not link:
            continue
        target = urljoin(list_url, link.get("href", ""))
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.hostname != BASE_HOST:
            continue
        query = dict(__import__("urllib.parse", fromlist=["parse_qsl"]).parse_qsl(parsed.query))
        notice_id = query.get("id")
        if not notice_id or not notice_id.isdigit():
            continue
        cells = row.find_all("td", recursive=False)
        if len(cells) < 3:
            continue
        title = cells[2].get_text(" ", strip=True)
        if not title:
            continue
        start, end = _dates(cells[1].get_text(" ", strip=True))
        stable = "allo-sedipualba-" + hashlib.sha256(f"{BASE_HOST}|{notice_id}".encode()).hexdigest()[:20]
        rows.append({
            "id": stable, "fuente": "sedipualba", "sede": BASE_HOST,
            "documento_id": notice_id, "url": target, "titulo": title,
            "fecha_publicacion": start, "fecha_fin": end,
            "fuente_lista": list_url,
        })
    pager = soup.find(id=re.compile(r"ddlPaginaAnuncios$"))
    page_count = len(pager.select("option")) if pager else 1
    return rows, max(page_count, 1)


def parse_notice_detail(document: str, detail_url: str) -> dict[str, Any]:
    """Extract detail text, publication stamp, category/procedure when exposed, and files."""
    soup = BeautifulSoup(document, "html.parser")
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    id_match = re.search(r"Código de anuncio:\s*(\d+)", text, re.I)
    stamp_match = _DATE_STAMP.search(text)
    published = _iso(*stamp_match.groups()[:3]) if stamp_match else None
    file_links: list[dict[str, str]] = []
    for anchor in soup.select('a[href*="documento.aspx"]'):
        target = urljoin(detail_url, anchor.get("href", ""))
        if urlparse(target).hostname != BASE_HOST or urlparse(target).scheme != "https":
            continue
        card = anchor.find_parent(class_="adjunto")
        label = ""
        if card:
            name = card.select_one(".adjunto-titulo")
            label = name.get_text(" ", strip=True) if name else ""
        label = label or anchor.get_text(" ", strip=True) or anchor.get("title") or "Documento del anuncio"
        item = {"titulo": label, "url": target}
        if card and card.get("data-clickable-url"):
            item["url_abrir"] = urljoin(detail_url, card["data-clickable-url"])
        file_links.append(item)
    category = None
    procedure = None
    # Keep any explicit metadata field if the platform exposes one on this page.
    for label, value in re.findall(r"(?:Área|Categoría|Procedimiento)\s*:?\s*([^:]{1,60})\s*:?\s*([^<]{1,200})", document, re.I):
        name = label.strip().lower()
        if name == "categoría":
            category = value.strip()
        elif name == "procedimiento":
            procedure = value.strip()
    result: dict[str, Any] = {"adjuntos": file_links}
    heading = soup.find("h2")
    if heading and heading.get_text(" ", strip=True):
        result["titulo_detalle"] = heading.get_text(" ", strip=True)
    if heading:
        body = heading.find_next_sibling("div")
        description = body.get_text(" ", strip=True) if body else ""
        if description:
            result["descripcion"] = description
    if id_match:
        result["codigo_anuncio"] = id_match.group(1)
    if published:
        result["fecha_sello_publicacion"] = published
    if category:
        result["categoria"] = category
    if procedure:
        result["procedimiento"] = procedure
    return result


def _page_form(document: str, page_index: int) -> dict[str, str]:
    soup = BeautifulSoup(document, "html.parser")
    form = soup.select_one("form")
    if not form:
        raise ValueError("Missing public notice-board form")
    data = {
        el.get("name"): el.get("value", "")
        for el in form.select('input[type="hidden"][name]')
    }
    data[PAGE_FIELD] = str(page_index)
    data["__EVENTTARGET"] = PAGE_FIELD
    data["__EVENTARGUMENT"] = ""
    return data


def _read_list(session: requests.Session, url: str, *, archive: bool) -> tuple[list[dict[str, Any]], int, bool]:
    response = session.get(url, timeout=30)
    response.raise_for_status()
    if urlparse(response.url).hostname != BASE_HOST:
        raise ValueError("Unexpected notice-board redirect")
    first, page_count = parse_notice_list(response.text, response.url)
    notices = {row["id"]: row for row in first}
    if not first:
        text = BeautifulSoup(response.text, "html.parser").get_text(" ", strip=True).lower()
        if re.search(r"no (?:se han encontrado|hay|existen) anuncios|sin anuncios publicados", text):
            return [], 1, False
        return [], 1, True
    pages = 1
    current_response = response
    for page_index in range(1, page_count):
        try:
            posted = session.post(current_response.url, data=_page_form(current_response.text, page_index), timeout=30)
            posted.raise_for_status()
        except requests.RequestException:
            return list(notices.values()), pages, True
        if urlparse(posted.url).hostname != BASE_HOST:
            return list(notices.values()), pages, True
        current, current_page_count = parse_notice_list(posted.text, posted.url)
        pages += 1
        if not current:
            return list(notices.values()), pages, True
        before = len(notices)
        for row in current:
            notices.setdefault(row["id"], row)
        if len(notices) == before and page_index + 1 < page_count:
            return list(notices.values()), pages, True
        if current_page_count != page_count:
            # A changing page count during a read could leave a gap.
            return list(notices.values()), pages, True
        current_response = posted
    return list(notices.values()), pages, False


def read_allo_anuncios(board_url: str, *, session: requests.Session | None = None) -> BoardResult:
    if urlparse(board_url).hostname != BASE_HOST or urlparse(board_url).scheme != "https":
        raise ValueError("Allo notice board must use its official HTTPS host")
    client = session or requests.Session()
    client.headers.update({"User-Agent": USER_AGENT})
    complete = True
    by_id: dict[str, dict[str, Any]] = {}
    pages_visited = 0
    # Active list and explicitly offered retired-notice archive are both official board views.
    for list_url, is_archive in ((BOARD, False), (ARCHIVE, True)):
        try:
            rows, pages, truncated = _read_list(client, list_url, archive=is_archive)
        except requests.RequestException:
            complete = False
            continue
        pages_visited += pages
        complete = complete and not truncated
        for row in rows:
            row["archivo"] = is_archive
            by_id.setdefault(row["id"], row)
    for row in by_id.values():
        try:
            detail = client.get(row["url"], timeout=30)
            detail.raise_for_status()
            if urlparse(detail.url).hostname != BASE_HOST:
                complete = False
                continue
            row.update(parse_notice_detail(detail.text, detail.url))
            if row.get("codigo_anuncio") and row["codigo_anuncio"] != row["documento_id"]:
                complete = False
        except requests.RequestException:
            complete = False
    return BoardResult(board_url=BOARD, anuncios=list(by_id.values()), clicks=max(0, pages_visited - 2), truncated=not complete)


def parse_siun_project(summary: dict[str, Any], detail: dict[str, Any]) -> dict[str, Any]:
    instrument_id = str(summary.get("idInstrumento") or "")
    if not instrument_id.isdigit() or str(detail.get("idInstrumento")) != instrument_id:
        raise ValueError("SIUN instrument identity mismatch")
    municipality_names = [m.get("denominacion", "") for m in summary.get("municipios", [])]
    if not any(str(name).strip().casefold() == "allo" for name in municipality_names):
        raise ValueError("SIUN instrument is not identified as Allo")
    docs = []
    for doc in detail.get("instrumentosDocumentos", []):
        url = doc.get("rutaFichero")
        if isinstance(url, str) and url.startswith("https://"):
            docs.append({"titulo": doc.get("denominacion"), "url": url, "tipo": doc.get("idTipoDocumento")})
    steps = detail.get("tramites") or []
    latest_step = steps[-1] if steps else {}
    phase = (latest_step.get("fase") or {}).get("denominacion")
    resolution = (latest_step.get("resolucion") or {}).get("denominacion")
    record = {
        "id": f"navarra-siun-allo-{instrument_id}",
        "municipio": "Allo", "codigo_ine": "31012",
        "titulo": summary.get("denominacion") or detail.get("denominacion"),
        "tipo": summary.get("tipoInstrumento"),
        "fase": phase,
        "fecha": None,
        "fecha_aprob": _iso_date(summary.get("fechaDefinitiva")),
        "url": SIUN_BASE + "#/instrumento/" + instrument_id,
        "url_api": SIUN_BASE + "api/Instrumentos/" + instrument_id,
        "url_documento": docs[0]["url"] if docs else None,
        "documentos": docs,
        "expediente": detail.get("numExpediente"),
        "descripcion": detail.get("descripcion"),
        "tramites": [
            {
                "fase": (step.get("fase") or {}).get("denominacion"),
                "resolucion": (step.get("resolucion") or {}).get("denominacion"),
                "fecha": _iso_date(step.get("fecha")),
                "fecha_resolucion": _iso_date(step.get("fechaResolucion")),
                "boletin_numero": step.get("numBon"),
                "anuncio_numero": step.get("numAnuncio"),
            }
            for step in steps
        ],
        "source": "ayuntamiento", "fuente": "SIUN - Gobierno de Navarra",
        "origen": "planeamiento_municipal_siun",
        "lat": None, "lon": None, "geometry": None,
        "publication_ready": False,
        "geometry_status": "SIUN record has no project geometry or coordinates",
    }
    if resolution:
        record["resolucion"] = resolution
    if detail.get("anulado") is True:
        record["anulado"] = True
    if detail.get("extinguido") is True:
        record["extinguido"] = True
    return record


def _iso_date(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    match = re.match(r"^(\d{4})-(\d{2})-(\d{2})", value)
    if not match:
        return None
    try:
        return datetime.strptime("-".join(match.groups()), "%Y-%m-%d").date().isoformat()
    except ValueError:
        return None


def read_siun_projects(*, session: requests.Session | None = None) -> list[dict[str, Any]]:
    """Read every current Allo planning instrument from the official SIUN API."""
    client = session or requests.Session()
    client.headers.update({"User-Agent": USER_AGENT})
    filters = {"municipios": [SIUN_MUNICIPIO_ID], "entidadesPoblacion": [], "tiposInstrumento": [], "aprobadoPosterior": True}
    page_size = 25
    start = 0
    summaries: list[dict[str, Any]] = []
    expected_pages: int | None = None
    while expected_pages is None or start // page_size < expected_pages:
        response = client.post(SIUN_QUERY + f"{start}/{page_size}", json=filters, timeout=30)
        response.raise_for_status()
        page = response.json()
        info = page.get("pagedInfo") or {}
        total_pages = int(info.get("totalPages") or 0)
        if expected_pages is None:
            expected_pages = total_pages
        elif total_pages != expected_pages:
            raise ValueError("SIUN page count changed during read")
        current = page.get("currentPage") or []
        if start < int(info.get("totalElements") or 0) and not current:
            raise ValueError("SIUN returned an empty page before the end")
        summaries.extend(current)
        start += page_size
    result = []
    for summary in summaries:
        names = [m.get("denominacion", "") for m in summary.get("municipios", [])]
        if not any(str(name).strip().casefold() == "allo" for name in names):
            raise ValueError("SIUN returned an instrument outside Allo")
        instrument_id = summary.get("idInstrumento")
        response = client.get(SIUN_BASE + f"api/Instrumentos/{instrument_id}", timeout=30)
        response.raise_for_status()
        result.append(parse_siun_project(summary, response.json()))
    return result


class AlloAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_allo_anuncios(board_url)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    update_licencias = lambda self, out_jsonl, state_path: self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = read_siun_projects()
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "count": len(rows), "source": SIUN_QUERY, "publication_ready": False}

    update_proyectos = lambda self, out_jsonl, state_path: self.backfill_proyectos(out_jsonl)
