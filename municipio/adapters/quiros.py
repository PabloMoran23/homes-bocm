"""Public municipal announcement boards and the linked Asturias planning register."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

CURRENT_BOARD = "https://quiros.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx"
CURRENT_ARCHIVE = CURRENT_BOARD + "?pub=false"
CURRENT_HOME = "https://quiros.sedelectronica.e-ayuntamiento.es/"
LEGACY_BOARD = "https://quiros.sede.e-ayuntamiento.es/action/infopublica?method=enter"
PLANNING_REGISTER = "https://www54.asturias.es/rpgur/action/publico/busquedaConsulta?method=listPublico"
QUIROS_RPGUR_ID = "53"
USER_AGENT = "homes-municipio-quiros/1.0"
DATE_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


def _iso(value: str | None) -> str | None:
    match = DATE_DMY.match((value or "").strip())
    if not match:
        return None
    try:
        return datetime(*(int(v) for v in (match[3], match[2], match[1]))).date().isoformat()
    except ValueError:
        return None


def _clean(value: str) -> str:
    return " ".join(value.split())


def _public_url(value: str) -> str:
    """Remove the transient legacy-board session token from public permalinks."""
    return re.sub(r";jsessionid=[^/?;]+", "", value, flags=re.I)


def _parse_current_list(page: str, board_url: str = CURRENT_BOARD) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    rows = []
    for row in soup.select("table.gridview tr"):
        link = row.select_one('a[href*="/tablondeanuncios/anuncio.aspx?id="]')
        if not link:
            continue
        target = _public_url(urljoin(board_url, link.get("href", "")))
        if urlparse(target).hostname != urlparse(board_url).hostname:
            continue
        notice_id = re.search(r"[?&]id=(\d+)", target)
        if not notice_id:
            continue
        ident = notice_id.group(1)
        title = _clean(link.get("title", "").replace("Haga clic aquí para ver el anuncio", ""))
        if not title:
            icon = link.find("img")
            title = _clean(icon.get("alt", "") if icon else row.get_text(" ", strip=True))
        cells = row.find_all("td", recursive=False)
        date_text = _clean(cells[1].get_text(" ", strip=True)) if len(cells) > 1 else ""
        dates = date_text.split(" - ", 1)
        rows.append({
            "id": f"quiros-sedipualba-{ident}", "fuente": "sedipualba_quiros",
            "documento_id": ident, "titulo": title, "url": target,
            "fecha_publicacion": _iso(dates[0]), "fecha_fin": _iso(dates[1] if len(dates) > 1 else None),
        })
    return rows


def _parse_legacy_list(page: str, board_url: str = LEGACY_BOARD) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser", from_encoding="iso-8859-15")
    table = next((t for t in soup.find_all("table")
                  if "Grupo 01.- Nuestro Ayuntamiento" in (t.get("summary") or "")), None)
    if table is None:
        return []
    rows = []
    for row in table.select("tr"):
        link = row.select_one('a[href*="infopublica_ver.action"]')
        if not link:
            continue
        target = _public_url(urljoin(board_url, link.get("href", "")))
        if urlparse(target).hostname != urlparse(board_url).hostname:
            continue
        match = re.search(r"[?&]id=(\d+)", target)
        cells = row.find_all("td")
        if not match or not cells:
            continue
        title = _clean((link.get("title") or link.get_text(" ", strip=True)).removeprefix("Mostrar "))
        # Legacy table columns are title, publication date, planned end date, action.
        values = [_clean(cell.get_text(" ", strip=True)) for cell in cells]
        rows.append({
            "id": f"quiros-legacy-{match.group(1)}", "fuente": "sede_legacy_quiros",
            "documento_id": match.group(1), "titulo": title, "url": target,
            "fecha_publicacion": _iso(values[1] if len(values) > 1 else None),
            "fecha_fin": _iso(values[2] if len(values) > 2 else None),
        })
    return rows


def _parse_current_detail(page: str, record: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    text = _clean(soup.get_text(" ", strip=True))
    if not record["titulo"] or "Código de anuncio" not in text:
        raise ValueError("La página no contiene el detalle público del anuncio")
    exposed = re.search(r"Expuesto actualmente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    attachments = []
    for a in soup.select('a[href*="/tablondeanuncios/documento.aspx"]'):
        href = _public_url(urljoin(record["url"], a.get("href", "")))
        if urlparse(href).hostname == urlparse(record["url"]).hostname:
            attachments.append({"titulo": _clean(a.get_text(" ", strip=True)), "url": href})
    return {**record,
            "fecha_publicacion": record.get("fecha_publicacion") or (_iso(exposed.group(1)) if exposed else None),
            "adjuntos": attachments}


def _parse_legacy_detail(page: str, record: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser", from_encoding="iso-8859-15")
    text = _clean(soup.get_text(" ", strip=True))
    if "Fecha Publicación" not in text or not record["titulo"]:
        raise ValueError("La página no contiene el detalle público del anuncio legacy")
    tables = soup.find_all("table")
    values = [_clean(td.get_text(" ", strip=True)) for table in tables for td in table.find_all("td")]
    publication = next((_iso(x) for x in values if _iso(x)), None)
    attachments = []
    for a in soup.select('a[href*="infopublica_descargar.action"]'):
        href = _public_url(urljoin(record["url"], a.get("href", "")))
        if urlparse(href).hostname == urlparse(record["url"]).hostname:
            attachments.append({"titulo": _clean(a.get_text(" ", strip=True)), "url": href})
    return {**record, "fecha_publicacion": record.get("fecha_publicacion") or publication,
            "adjuntos": attachments}


def _current_listing_pages(session: requests.Session, source: str, first_html: str) -> tuple[list[str], int]:
    soup = BeautifulSoup(first_html, "html.parser")
    form = soup.find("form")
    area_name = "ctl00$ctl00$cphM$cph$ddlArea"
    page_name = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
    page_select = soup.find("select", attrs={"name": page_name})
    if not form or not page_select:
        raise ValueError("El tablón actual no expone formulario/paginador público")
    options = [opt.get("value", "") for opt in page_select.select("option")]
    if not options:
        options = ["0"]
    if len(options) > 60:
        raise ValueError("Más de 60 páginas en paginador")
    hidden = {field.get("name"): field.get("value", "")
              for field in form.select('input[type="hidden"][name]')}
    hidden.update({"__EVENTARGUMENT": "", area_name: "61", page_name: options[0]})
    hidden["__EVENTTARGET"] = area_name
    response = session.post(source, data=hidden, timeout=35)
    response.raise_for_status()
    pages = [response.text]
    clicks = 1
    for option in options[1:]:
        page_soup = BeautifulSoup(pages[-1], "html.parser")
        form = page_soup.find("form")
        if not form:
            raise ValueError("Se perdió el formulario al paginar el tablón actual")
        hidden = {field.get("name"): field.get("value", "")
                  for field in form.select('input[type="hidden"][name]')}
        hidden.update({"__EVENTARGUMENT": "", area_name: "61", page_name: option})
        hidden["__EVENTTARGET"] = page_name
        response = session.post(source, data=hidden, timeout=35)
        response.raise_for_status()
        pages.append(response.text)
        clicks += 1
    return pages, clicks


def _next_page(soup: BeautifulSoup, base_url: str) -> str | None:
    for a in soup.select('a[href]'):
        label = _clean(a.get_text(" ", strip=True)).lower()
        rel = a.get("rel", [])
        if isinstance(rel, str):
            rel = rel.split()
        if "next" in rel or label in {"siguiente", "next", ">", "›", "»"}:
            target = urljoin(base_url, a["href"])
            if urlparse(target).hostname == urlparse(base_url).hostname and target != base_url:
                return target
    return None


def _parse_planning_results(page: str, page_url: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser", from_encoding="iso-8859-1")
    rows = []
    for row in soup.select("tr"):
        cells = [_clean(cell.get_text(" ", strip=True)) for cell in row.find_all("td", recursive=False)]
        link = row.select_one('a[href*="gestionConsulta?method=retrieve"]')
        if not link or len(cells) < 7 or "QUIRÓS" not in " ".join(cells).upper():
            continue
        target = urljoin(page_url, link["href"])
        title = cells[4]
        if not title:
            continue
        ident = re.search(r"[?&]idInstrumento=(\d+)", target)
        key = ident.group(1) if ident else hashlib.sha256(target.encode()).hexdigest()[:20]
        rows.append({
            "id": f"quiros-rpgur-{key}", "municipio": "Quirós", "codigo_ine": "33053",
            "titulo": title, "tipo": cells[3], "fase": cells[6],
            "expediente": cells[5],
            "url": target, "url_listado": page_url, "source": "registro_planeamiento_asturias",
            "origen": "registro_publico_rpgur", "publication_ready": False,
            "lat": None, "lon": None, "geometry": None,
            "geometry_status": "El registro consultado no aporta geometría en el listado público",
        })
    return rows


class QuirosAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture current and archived official municipal notices without filtering."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.quiros.es")
        self._session_factory: Callable[[], requests.Session] = requests.Session

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = self._session_factory()
        session.headers.update({"User-Agent": USER_AGENT})
        records: dict[str, dict[str, Any]] = {}
        failures = []
        pages = 0
        pagination_clicks = 0
        for source, parser, detail_parser in (
            (CURRENT_BOARD, _parse_current_list, _parse_current_detail),
            (CURRENT_ARCHIVE, _parse_current_list, _parse_current_detail),
            (LEGACY_BOARD, _parse_legacy_list, _parse_legacy_detail),
        ):
            try:
                response = session.get(source, timeout=35)
                response.raise_for_status()
                pages += 1
                page_url, page_text = response.url, response.text
                seen_pages = set()
                if source in {CURRENT_BOARD, CURRENT_ARCHIVE}:
                    # The site has two paginated boards; select the municipal
                    # area explicitly so records from courts/other agencies do
                    # not enter the municipal capture.
                    page_texts, clicks = _current_listing_pages(session, source, page_text)
                    pages += clicks
                    pagination_clicks += clicks
                    for page_text in page_texts:
                        listing = parser(page_text, source)
                        if not listing:
                            raise ValueError(f"El listado oficial no contiene filas: {source}")
                        for row in listing:
                            if row["id"] in records:
                                continue
                            try:
                                detail = session.get(row["url"], timeout=35)
                                detail.raise_for_status()
                                pages += 1
                                records[row["id"]] = detail_parser(detail.text, row)
                            except Exception:
                                failures.append(row["url"])
                    continue
                while page_url and page_url not in seen_pages:
                    seen_pages.add(page_url)
                    listing = parser(page_text, source)
                    if not listing:
                        if not seen_pages or len(seen_pages) == 1:
                            raise ValueError(f"El listado oficial no contiene filas: {source}")
                    for row in listing:
                        if row["id"] in records:
                            continue
                        try:
                            detail = session.get(row["url"], timeout=35)
                            detail.raise_for_status()
                            pages += 1
                            records[row["id"]] = detail_parser(detail.text, row)
                        except Exception:
                            failures.append(row["url"])
                    next_url = _next_page(BeautifulSoup(page_text, "html.parser"), page_url)
                    if next_url in seen_pages:
                        failures.append(f"pagination loop at {next_url}")
                        break
                    if next_url:
                        page = session.get(next_url, timeout=35)
                        page.raise_for_status()
                        pages += 1
                        pagination_clicks += 1
                        page_url, page_text = page.url, page.text
                    else:
                        page_url = ""
            except Exception as exc:
                failures.append(f"{source}: {type(exc).__name__}: {exc}")
        if not records and failures:
            raise RuntimeError("No se pudo leer ningún tablón oficial de Quirós: " + "; ".join(failures))
        return BoardResult(board_url=board_url, anuncios=list(records.values()),
                           clicks=pagination_clicks, truncated=bool(failures))

    def _write(self, path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = requests.Session()
        session.headers.update({"User-Agent": USER_AGENT})
        response = session.get(PLANNING_REGISTER, timeout=35)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser", from_encoding="iso-8859-1")
        form = soup.find("form", attrs={"name": "busquedaEstandarForm"})
        if not form:
            raise ValueError("El Registro de Planeamiento de Asturias no muestra su buscador público")
        data = {field.get("name"): field.get("value", "")
                for field in form.select('input[type="hidden"][name]')}
        data.update({"ambito": "MUN", "idConcejo": QUIROS_RPGUR_ID, "expediente": "",
                     "clasificacion": "", "codigo": "", "estado": "", "denominacion": ""})
        result_url = urljoin(response.url, form.get("action", ""))
        response = session.post(result_url, data=data, timeout=35)
        response.raise_for_status()
        rows = _parse_planning_results(response.text, response.url)
        visited = {response.url}
        while (next_url := _next_page(BeautifulSoup(response.content, "html.parser", from_encoding="iso-8859-1"), response.url)):
            if next_url in visited:
                raise ValueError("Bucle de paginación en el registro RPGUR de Quirós")
            visited.add(next_url)
            response = session.get(next_url, timeout=35)
            response.raise_for_status()
            rows.extend(_parse_planning_results(response.text, response.url))
        # Stable IDs deduplicate repeated rows should the register expose overlapping pages.
        unique = {row["id"]: row for row in rows}
        if not unique:
            raise ValueError("El Registro RPGUR no devolvió instrumentos para Quirós")
        return {**self._write(out_jsonl, list(unique.values())), "source": PLANNING_REGISTER,
                "publication_ready": False, "pages": len(visited)}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
