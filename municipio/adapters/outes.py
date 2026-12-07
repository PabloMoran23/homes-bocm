"""Outes municipal notice boards and official planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

WEBSITE_BOARD = "https://www.outes.gal/gl/anuncios"
SEDE_BOARD = "https://outes.sedelectronica.gal/board/"
PXOM_URL = "https://www.outes.gal/gl/pxom"
_DATE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_FIELDS = {
    "class_name": "titulo", "class_folderCode": "expediente",
    "class_folderName": "procedimiento", "class_boardCategory": "categoria",
    "class_description": "descripcion", "class_dateFrom": "fecha_publicacion",
    "class_startDate": "fecha_publicacion", "class_endDate": "fecha_fin",
    "class_dateTo": "fecha_fin",
}
_TAG = re.compile(r"<[^>]+>")


def _iso(value: str) -> str | None:
    match = _DATE.fullmatch(value.strip())
    if not match:
        return None
    try:
        return datetime(int(match[3]), int(match[2]), int(match[1])).date().isoformat()
    except ValueError:
        return None


def _text(value: str) -> str:
    return re.sub(r"\s+", " ", BeautifulSoup(value, "html.parser").get_text(" ", strip=True)).strip()


def _stable_id(source: str, identity: str) -> str:
    return "outes-" + hashlib.sha256(f"{source}|{identity}".encode("utf-8")).hexdigest()[:24]


def _official_url(value: str) -> str:
    parsed = urlparse(value)
    if parsed.hostname == "outes.gal":
        return parsed._replace(scheme="https", netloc="www.outes.gal").geturl()
    return value


def parse_website_board(page: str, page_url: str = WEBSITE_BOARD) -> list[dict[str, Any]]:
    """Parse every announcement card from the municipality's archive page."""
    soup = BeautifulSoup(page, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for heading in soup.select("h5"):
        title_link = heading.select_one("a[href]")
        if not title_link:
            continue
        card = heading.parent
        title = title_link.get_text(" ", strip=True)
        url = urljoin(page_url, title_link["href"])
        if urlparse(url).hostname not in {"www.outes.gal", "outes.gal"}:
            continue
        date_text = ""
        for sibling in heading.find_next_siblings():
            if sibling.name == "span" and _iso(sibling.get_text(" ", strip=True)):
                date_text = sibling.get_text(" ", strip=True)
                break
            if sibling.name == "h5":
                break
        date = _iso(date_text)
        paragraphs = [p.get_text(" ", strip=True) for p in card.select("p")
                      if p.get_text(" ", strip=True) and not (
                          p.select_one("a[href]") and p.get_text(" ", strip=True) ==
                          p.select_one("a[href]").get_text(" ", strip=True))]
        attachments = []
        for link in card.select("a[href]"):
            href = urljoin(page_url, link["href"])
            if href != url and href not in [item["url"] for item in attachments]:
                attachments.append({"titulo": link.get_text(" ", strip=True), "url": href})
        identity = url
        record = {
            "id": _stable_id("web", identity), "fuente": "outes_web", "fuente_origen": "outes_web",
            "sede": "www.outes.gal", "url": url, "titulo": title,
            "fecha_publicacion": date, "descripcion": "\n".join(paragraphs),
            "adjuntos": attachments,
        }
        rows[record["id"]] = record
    return list(rows.values())


def read_website_archive(*, get: Callable[..., Any] = requests.get,
                         max_pages: int = 20) -> tuple[list[dict[str, Any]], int, bool]:
    """Follow the archive's undocumented ``?page=N`` pages through its empty end page."""
    rows: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    for number in range(1, max_pages + 1):
        url = WEBSITE_BOARD if number == 1 else f"{WEBSITE_BOARD}?page={number}"
        response = get(url, timeout=30, headers={"User-Agent": "homes-municipio-outes/1.0"})
        response.raise_for_status()
        pages += 1
        if urlparse(response.url).hostname not in {"www.outes.gal", "outes.gal"}:
            truncated = True
            break
        soup = BeautifulSoup(response.text, "html.parser")
        heading = soup.select_one("h1.titular-h1-web")
        if not heading or heading.get_text(" ", strip=True).casefold() not in {"taboleiro de anuncios", "tablón de anuncios"}:
            truncated = True
            break
        page_rows = parse_website_board(response.text, response.url)
        if not page_rows:
            if not rows:
                truncated = True
            break
        for row in page_rows:
            rows.setdefault(row["id"], row)
    else:
        truncated = True
    return list(rows.values()), pages, truncated


def parse_sede_rows(page: str, board_url: str = SEDE_BOARD) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.AdvertisementBoardListPanel")
    if table is None:
        return []
    rows = []
    for tr in table.select("tbody tr"):
        cells = {key: cell.get_text(" ", strip=True) for key, cell in
                 ((td.get("class", [""])[0], td) for td in tr.select("td[class]"))}
        values: dict[str, Any] = {}
        for css, dest in _FIELDS.items():
            if cells.get(css) and not values.get(dest):
                values[dest] = cells[css]
        title = values.get("titulo", "")
        if not title:
            continue
        for key in ("fecha_publicacion", "fecha_fin"):
            values[key] = _iso(values.get(key, ""))
        link = tr.select_one("a[href*='/preview-document/']")
        doc_id = None
        doc_url = board_url
        if link:
            doc_url = urljoin(board_url, link["href"])
            m = re.search(r"/preview-document/([^/?]+)", urlparse(doc_url).path)
            doc_id = m.group(1) if m else None
        attachments = []
        for a in tr.select("a[href]"):
            target = urljoin(board_url, a["href"])
            if target != doc_url:
                attachments.append({"titulo": a.get_text(" ", strip=True), "url": target})
        identity = doc_id or "|".join(str(values.get(k) or "") for k in ("expediente", "titulo", "fecha_publicacion"))
        rows.append({"id": _stable_id("sede:" + urlparse(board_url).netloc, identity),
                     "fuente": "outes_sede", "fuente_origen": "outes_sede", "sede": urlparse(board_url).netloc,
                     "documento_id": doc_id, "url": doc_url, **values,
                     "adjuntos": attachments})
    return rows


def _more_url(page: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    more = soup.select_one(".more_results button[onclick]")
    if not more:
        return None
    match = re.search(r"wicketAjaxGet\(['\"]([^'\"]+)", more.get("onclick", ""))
    return match.group(1) if match else None


def _ajax_rows(payload: str, board_url: str) -> tuple[list[dict[str, Any]], str | None, bool]:
    try:
        root = ET.fromstring(payload)
    except ET.ParseError:
        return [], None, False
    if root.tag != "ajax-response":
        return [], None, False
    rows: list[dict[str, Any]] = []
    more_page = None
    pager_found = False
    for component in root.findall("component"):
        fragment = component.text or ""
        if "<tr" in fragment and "class_name" in fragment:
            rows.extend(parse_sede_rows("<table class='AdvertisementBoardListPanel'><tbody>" + fragment +
                                        "</tbody></table>", board_url))
        fragment_soup = BeautifulSoup(fragment, "html.parser")
        pager = fragment_soup.select_one(".more_results")
        hidden_pager = fragment_soup.select_one("div[id][style*='display:none']")
        if pager:
            pager_found = True
            if "display:none" not in pager.get("style", "").replace(" ", ""):
                more_page = _more_url(fragment)
        elif hidden_pager:
            # Wicket replaces an exhausted pager with its compact, hidden div.
            pager_found = True
    return rows, more_page, pager_found


def read_sede_board(board_url: str, *, get: Callable[..., Any] = requests.get,
                    max_pages: int = 100, delay_s: float = 0.15) -> BoardResult:
    """Read the esPublico-style Wicket board with its session-bound 'Máis' pages."""
    session = requests.Session() if get is requests.get else None
    fetch = session.get if session else get
    first = fetch(board_url, timeout=30, headers={"User-Agent": "homes-municipio-outes/1.0"})
    first.raise_for_status()
    by_id = {row["id"]: row for row in parse_sede_rows(first.text, board_url)}
    if not by_id:
        raise ValueError(f"No se reconoce el tablón de la sede: {board_url}")
    next_url = _more_url(first.text)
    seen: set[str] = set()
    pages = 0
    truncated = False
    while next_url:
        if pages >= max_pages or next_url in seen:
            truncated = True
            break
        seen.add(next_url)
        if delay_s:
            time.sleep(delay_s)
        response = fetch(urljoin(board_url, next_url), timeout=30,
                         headers={"User-Agent": "homes-municipio-outes/1.0", "Wicket-Ajax": "true",
                                  "Wicket-Ajax-BaseURL": "board/", "Accept": "text/xml"})
        pages += 1
        try:
            response.raise_for_status()
        except requests.RequestException:
            truncated = True
            break
        rows, following, pager_found = _ajax_rows(response.text, board_url)
        if not pager_found:
            truncated = True
            break
        if not rows:
            if following:
                truncated = True
            break
        for row in rows:
            by_id.setdefault(row["id"], row)
        next_url = following
    return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=pages, truncated=truncated)


def parse_pxom(page: str, source_url: str = PXOM_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    text = soup.get_text(" ", strip=True)
    if "Plan xeral de ordenación municipal" not in text and "Plan general de ordenación municipal" not in text:
        raise ValueError("La página municipal ya no acredita el PXOM vigente")
    documents = []
    for a in soup.select("a[href]"):
        href = _official_url(urljoin(source_url, a["href"]))
        if ".pdf" in urlparse(href).path.lower() and href not in [x["url"] for x in documents]:
            documents.append({"titulo": a.get_text(" ", strip=True), "url": href})
    return [{"id": "outes-pxom-vigente-15062", "municipio": "Outes", "codigo_ine": "15062",
             "titulo": "Plan xeral de ordenación municipal (PXOM) de Outes", "tipo": "PXOM",
             "fase": "aprobación definitiva", "fecha": None, "fecha_aprob": "2011-01-11",
             "url": source_url, "documentos": documents, "source": "ayuntamiento",
             "origen": "planeamiento_vigente", "publication_ready": False,
             "lat": None, "lon": None, "geometry": None,
             "geometry_status": "No se verificó geometría municipal en el registro consultado"}]


class OutesAyuntamientoAdapter(AyuntamientoAdapter):
    """All municipal announcement archive entries and active electronic notices."""
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.outes.gal")

    def read_anuncios(self, board_url: str) -> BoardResult:
        errors = []
        all_rows: dict[str, dict[str, Any]] = {}
        truncated = False
        clicks = 0
        try:
            page_rows, visited, site_truncated = read_website_archive()
            clicks += max(visited - 1, 0)
            truncated = truncated or site_truncated
            if not page_rows:
                raise ValueError("El archivo municipal no devolvió anuncios")
            all_rows.update((row["id"], row) for row in page_rows)
        except Exception as exc:  # noqa: BLE001 - preserve partial data and signal coverage gap
            errors.append(f"archivo web: {type(exc).__name__}: {exc}")
            truncated = True
        try:
            result = read_sede_board(board_url)
            clicks += result.clicks
            truncated = truncated or result.truncated
            for row in result.anuncios:
                all_rows.setdefault(row["id"], row)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"sede: {type(exc).__name__}: {exc}")
            truncated = True
        if not all_rows:
            raise RuntimeError("; ".join(errors) or "Los tablones oficiales no devolvieron avisos")
        # Merge identical entries that appear in both official boards by exact title/date.
        unique: dict[str, dict[str, Any]] = {}
        by_content: dict[tuple[str, str], str] = {}
        for row in all_rows.values():
            title = re.sub(r"\s+", " ", str(row.get("titulo") or "").strip().casefold())
            key = (title, str(row.get("fecha_publicacion") or ""))
            prior_id = by_content.get(key)
            if prior_id and unique[prior_id].get("fuente_origen") != row.get("fuente_origen"):
                prior = unique[prior_id]
                prior.setdefault("fuentes_relacionadas", []).append(row["url"])
                prior.setdefault("adjuntos", []).extend(a for a in row.get("adjuntos", []) if a not in prior.get("adjuntos", []))
            else:
                unique[row["id"]] = row
                by_content.setdefault(key, row["id"])
        return BoardResult(board_url=board_url, anuncios=list(unique.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PXOM_URL, timeout=30, headers={"User-Agent": "homes-municipio-outes/1.0"})
        response.raise_for_status()
        return self._write(out_jsonl, parse_pxom(response.text, response.url))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
