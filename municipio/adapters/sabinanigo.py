"""Read the complete public Sabiñánigo Sedipualba notice archive."""
from __future__ import annotations

import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://sabinanigo.sedipualba.es/tablondeanuncios/default.aspx?pub=false"
CURRENT = "https://sabinanigo.sedipualba.es/tablondeanuncios/default.aspx"
RSS = "https://sabinanigo.sedipualba.es/tablondeanuncios/tablon_rss.aspx"
ARCHIVE = "https://sabinanigo.sedipualba.es/tablondeanuncios/default.aspx?pub=false"
PLANNING = "https://idearagon.aragon.es/inventarioSIUa/inventarioSIUA.jsp?CARPETA=22199_Sabinanigo&CMUNIINE=22199"
NORMATIVE_PAGE = "https://www.xn--sabinigo-cza3n.es/textos-normativos-en-tramitacion"
EXPOSURE_PAGE = "https://www.xn--sabinigo-cza3n.es/documentos-sometidos-a-exposicion-publica"
PAGE_SELECT = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
YEAR_SELECT = "ctl00$ctl00$cphM$cph$ddlAño"
SEARCH_BUTTON = "ctl00$ctl00$cphM$cph$btnBuscar"
DATE_RANGE = re.compile(r"(\d{1,2}/\d{1,2}/\d{4})\s*-\s*(\d{1,2}/\d{1,2}/\d{4})")


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_notice_rows(document: str, page_url: str) -> list[dict[str, Any]]:
    """Extract every notice row on an official Sedipualba listing page."""
    soup = BeautifulSoup(document, "html.parser")
    rows: list[dict[str, Any]] = []
    for tr in soup.select("tr"):
        link = tr.select_one("a[href*='anuncio.aspx?id=']")
        if link is None:
            continue
        href = urljoin(page_url, link.get("href", ""))
        match = re.search(r"[?&]id=(\d+)", href)
        cells = [cell.get_text(" ", strip=True) for cell in tr.select("td")]
        text = " ".join(cells)
        title = link.get("title", "").strip()
        if not title or "Haga clic" in title:
            image = link.select_one("img[alt]")
            title = image.get("alt", "").strip() if image else ""
        if not title and cells:
            title = next((value for value in reversed(cells) if value), "")
        date_match = DATE_RANGE.search(text)
        if not match or not title:
            continue
        notice_id = match.group(1)
        rows.append({
            "id": f"sabinanigo-sedipualba-{notice_id}",
            "origen": "tablon_sedipualba",
            "fuente": "sedipualba",
            "sede": "sabinanigo.sedipualba.es",
            "documento_id": notice_id,
            "url": href,
            "titulo": title,
            "fecha_publicacion": _iso(date_match.group(1)) if date_match else None,
            "fecha_fin": _iso(date_match.group(2)) if date_match else None,
        })
    return rows


def parse_archive_page(document: str, page_url: str = ARCHIVE) -> tuple[list[dict[str, Any]], int, int]:
    """Return archive page rows, selected page index, and total page count."""
    soup = BeautifulSoup(document, "html.parser")
    select = soup.select_one(f"select[name='{PAGE_SELECT}']")
    if select is None:
        raise ValueError("El listado del tablón no contiene el selector de páginas")
    selected = select.select_one("option[selected]") or select.select_one("option")
    if selected is None:
        raise ValueError("El selector del tablón no tiene páginas")
    return parse_notice_rows(document, page_url), int(selected.get("value", "0")), len(select.select("option"))


def parse_detail(document: str, detail_url: str) -> dict[str, Any]:
    """Extract exact detail metadata and all linked official attachments."""
    soup = BeautifulSoup(document, "html.parser")
    text = soup.get_text(" ", strip=True)
    code = re.search(r"C[oó]digo de anuncio:\s*(\d+)", text, re.I)
    attachments: dict[str, dict[str, str]] = {}
    for link in soup.select("a[href]"):
        href = urljoin(detail_url, link.get("href", ""))
        if "/tablondeanuncios/documento.aspx" not in href:
            continue
        label = link.get_text(" ", strip=True)
        if not label:
            parent = link.find_parent(class_="adjunto")
            heading = parent.select_one(".adjunto-titulo") if parent else None
            label = heading.get_text(" ", strip=True) if heading else ""
        if not label:
            label = "Documento oficial"
        attachments[href] = {"titulo": label, "url": href}
    exposed = re.search(
        r"Expuesto\s+(?:actualmente|anteriormente)\s+desde el día\s+(\d{1,2}/\d{1,2}/\d{4})(?:\s+al\s+(\d{1,2}/\d{1,2}/\d{4}))?",
        text, re.I,
    )
    stamp = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})\s+(\d{1,2}:\d{2})", text, re.I)
    return {
        "codigo_anuncio": code.group(1) if code else None,
        "documentos": list(attachments.values()),
        "expuesto_desde": _iso(exposed.group(1)) if exposed else None,
        "expuesto_hasta": _iso(exposed.group(2)) if exposed and exposed.group(2) else None,
        "sello_fecha": _iso(stamp.group(1)) if stamp else None,
        "sello_hora": stamp.group(2) if stamp else None,
    }


def parse_normative_documents(document: str) -> list[dict[str, Any]]:
    """Read the source's exposed consultation-resolution archive as published."""
    soup = BeautifulSoup(document, "html.parser")
    title = soup.find(string=re.compile("Textos normativos en tramitación", re.I))
    if title is None:
        raise ValueError("La página de textos normativos cambió o no es accesible")
    rows: dict[str, dict[str, Any]] = {}
    for link in soup.select("a[href]"):
        href = urljoin(NORMATIVE_PAGE, link.get("href", ""))
        match = re.search(r"/documents/\d+/([0-9a-f-]{36})(?:\?|$)", href, re.I)
        label = link.get_text(" ", strip=True)
        if not match or not label:
            continue
        key = match.group(1).lower()
        rows[key] = {
            "id": f"sabinanigo-transparencia-{key}",
            "origen": "transparencia_textos_normativos",
            "fuente": "transparencia_municipal",
            "sede": "www.xn--sabinigo-cza3n.es",
            "documento_id": key,
            "url": NORMATIVE_PAGE,
            "url_documento": href,
            "titulo": label,
            "categoria": "Textos normativos en tramitación",
            "fecha_publicacion": None,
            "fecha_fin": None,
            "documentos": [{"titulo": label, "url": href}],
        }
    if not rows and "Actualmente no hay ningún texto normativo en tramitación" not in soup.get_text(" ", strip=True):
        raise ValueError("No se encontraron documentos ni mensaje oficial de listado vacío")
    return list(rows.values())


def _form_data(document: str, page_index: int) -> dict[str, str]:
    soup = BeautifulSoup(document, "html.parser")
    form = soup.select_one("form#aspnetForm")
    if form is None:
        raise ValueError("No se encontró el formulario del archivo Sedipualba")
    data: dict[str, str] = {}
    for field in form.select("input[name]"):
        if field.get("type", "text").lower() == "hidden":
            data[field["name"]] = field.get("value", "")
    for select in form.select("select[name]"):
        selected = select.select_one("option[selected]") or select.select_one("option")
        if selected:
            data[select["name"]] = selected.get("value", "")
    data[PAGE_SELECT] = str(page_index)
    data["__EVENTTARGET"] = PAGE_SELECT
    data["__EVENTARGUMENT"] = ""
    return data


def _read_archive(
    get: Callable[[str], str],
    post: Callable[[str, dict[str, str]], str],
    *,
    delay: float = 0,
) -> tuple[list[dict[str, Any]], int, bool]:
    first = get(ARCHIVE)
    rows, selected, pages = parse_archive_page(first)
    if selected != 0:
        raise ValueError("El archivo no comenzó en la primera página")
    pages_visited = 1
    seen = {row["id"] for row in rows}
    complete = True
    page_html = first
    for page_index in range(1, pages):
        if delay:
            time.sleep(delay)
        try:
            page_html = post(ARCHIVE, _form_data(page_html, page_index))
            page_rows, active_page, page_count = parse_archive_page(page_html)
            pages_visited += 1
            if active_page != page_index or page_count != pages:
                complete = False
                break
            if not page_rows:
                complete = False
                break
            for row in page_rows:
                if row["id"] not in seen:
                    seen.add(row["id"])
                    rows.append(row)
        except Exception:
            complete = False
            break
    return rows, pages_visited, complete


def _read_year_archives(
    get: Callable[[str], str],
    post: Callable[[str, dict[str, str]], str],
    *,
    delay: float = 0,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Enumerate all year filters and every page each filter exposes."""
    seed = get(ARCHIVE)
    pages_visited = 1
    soup = BeautifulSoup(seed, "html.parser")
    years = soup.select_one(f"select[name='{YEAR_SELECT}']")
    if years is None:
        raise ValueError("El archivo no contiene el selector de años")
    year_values = [option.get("value", "") for option in years.select("option") if option.get("value")]
    if not year_values:
        raise ValueError("El selector del archivo no ofrece años")
    rows_by_id: dict[str, dict[str, Any]] = {}
    complete = True
    for year in year_values:
        if delay:
            time.sleep(delay)
        form = _form_data(seed, 0)
        form[YEAR_SELECT] = year
        form[SEARCH_BUTTON] = "Buscar"
        form["__EVENTTARGET"] = YEAR_SELECT
        try:
            page_html = post(ARCHIVE, form)
            pages_visited += 1
            page_soup = BeautifulSoup(page_html, "html.parser")
            if "No se han encontrado anuncios" in page_soup.get_text(" ", strip=True):
                continue
            page_rows, active_page, page_count = parse_archive_page(page_html)
            if active_page != 0:
                complete = False
                continue
            for record in page_rows:
                rows_by_id.setdefault(record["id"], record)
            for index in range(1, page_count):
                if delay:
                    time.sleep(delay)
                page_html = post(ARCHIVE, _form_data(page_html, index))
                pages_visited += 1
                page_rows, active_page, seen_page_count = parse_archive_page(page_html)
                if active_page != index or seen_page_count != page_count or not page_rows:
                    complete = False
                    break
                for record in page_rows:
                    rows_by_id.setdefault(record["id"], record)
        except Exception:
            complete = False
    return list(rows_by_id.values()), pages_visited, complete


class SabinanigoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sabinanigo.sedipualba.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-sabinanigo/1.0"}

        def get(url: str) -> str:
            response = session.get(url, headers=headers, timeout=40)
            response.raise_for_status()
            return response.text

        def post(url: str, data: dict[str, str]) -> str:
            response = session.post(url, data=data, headers=headers, timeout=40)
            response.raise_for_status()
            return response.text

        delay = float(self.config.get("request_delay_s", 0.05))
        rows, pages, complete = _read_year_archives(get, post, delay=delay)
        by_id = {row["id"]: row for row in rows}
        # Current notices are a distinct official listing, with dates visible
        # in its rows. The RSS is also read and unioned below.
        try:
            for record in parse_notice_rows(get(CURRENT), CURRENT):
                by_id.setdefault(record["id"], record)
        except Exception:
            complete = False
        try:
            for record in parse_normative_documents(get(NORMATIVE_PAGE)):
                by_id.setdefault(record["id"], record)
            exposure_html = BeautifulSoup(get(EXPOSURE_PAGE), "html.parser").get_text(" ", strip=True)
            if "Actualmente no hay ningún documento sometido a información pública" not in exposure_html:
                complete = False
        except Exception:
            complete = False
        # RSS is an official exposed list. Union it with the archive by stable
        # announcement ID; a failure is a coverage gap, not an empty feed.
        try:
            rss = ET.fromstring(get(RSS))
            if rss.tag.lower() != "rss":
                raise ValueError("La respuesta RSS no contiene RSS válido")
            items = rss.findall(".//item")
            for item in items:
                fields = {child.tag.lower(): (child.text or "").strip() for child in item}
                href = fields.get("link")
                title = fields.get("title")
                if not href or not title:
                    continue
                match = re.search(r"[?&]id=(\d+)", href)
                if not match:
                    continue
                notice_id = match.group(1)
                key = f"sabinanigo-sedipualba-{notice_id}"
                record = {
                    "id": key, "fuente": "sedipualba", "sede": "sabinanigo.sedipualba.es",
                    "documento_id": notice_id, "url": href,
                    "titulo": title,
                    "fecha_publicacion": None, "fecha_fin": None,
                }
                if fields.get("pubdate"):
                    try:
                        from email.utils import parsedate_to_datetime
                        record["fecha_publicacion"] = parsedate_to_datetime(fields["pubdate"]).date().isoformat()
                    except (TypeError, ValueError, OverflowError):
                        pass
                by_id.setdefault(key, record)
        except Exception:
            complete = False

        detail_failures = False
        for index, row in enumerate(by_id.values()):
            if row.get("fuente") == "transparencia_municipal":
                continue
            if delay and index:
                time.sleep(delay)
            try:
                row.update(parse_detail(get(row["url"]), row["url"]))
            except Exception:
                detail_failures = True

        return BoardResult(
            board_url=board_url or BOARD,
            anuncios=list(by_id.values()),
            clicks=max(pages - 1, 0),
            truncated=not complete or detail_failures,
        )

    @staticmethod
    def parse_projects(document: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(document, "html.parser")
        table = soup.find("table")
        if table is None:
            raise ValueError("El inventario SIUa no contiene la tabla oficial de planeamiento")
        records = []
        for tr in table.select("tr"):
            cells = tr.find_all(["td", "th"], recursive=False)
            values = [cell.get_text(" ", strip=True) for cell in cells]
            if len(values) < 12 or values[0] != "22199" or values[2].casefold() != "sabiñánigo":
                continue
            links = [urljoin(PLANNING, a.get("href", "")) for a in tr.select("a[href]")]
            records.append({
                "id": "sabinanigo-siu-a-pgou-22199",
                "municipio": "Sabiñánigo", "codigo_ine": "22199",
                "titulo": "Plan General de Ordenación Urbana de Sabiñánigo",
                "tipo": values[7] or "PGOU",
                "fecha_aprob": _iso(values[8]),
                "fecha_publicacion": _iso(values[9]),
                "fecha_publicacion_normas": _iso(values[10]),
                "url": PLANNING,
                "documentos": [{"titulo": a.get_text(" ", strip=True), "url": urljoin(PLANNING, a.get("href", ""))}
                               for a in tr.select("a[href]")],
                "source": "ayuntamiento", "origen": "inventario_oficial_siua",
                "publication_ready": False, "geometry_status": "unavailable",
                "lat": None, "lon": None, "geometry": None,
            })
        if not records:
            raise ValueError("SIUa no devolvió el registro PGOU de Sabiñánigo")
        return records

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING, timeout=45, headers={"User-Agent": "homes-municipio-sabinanigo/1.0"})
        response.raise_for_status()
        rows = self.parse_projects(response.text)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias concedidas"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
