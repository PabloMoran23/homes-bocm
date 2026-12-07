"""Read Bera's public Sedipualba notice board and its official document links."""
from __future__ import annotations

import json
import re
from email.utils import parsedate_to_datetime
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable
from pathlib import Path
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sedeelectronica.bera.eus/tablondeanuncios/"
HOST = "sedeelectronica.bera.eus"
USER_AGENT = "homes-municipio-bera/1.0 (public notice capture)"
SIUN_BASE = "https://administracionelectronica.navarra.es/SIUN_Consulta/"
_DATE = re.compile(r"\d{4}/\d{2}/\d{2}")


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y/%m/%d").date().isoformat()
    except ValueError:
        return None


def _page_options(html: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser")
    selector = soup.select_one('select[name$="ddlPaginaAnuncios"]')
    return [str(option.get("value", "")) for option in selector.select("option")] if selector else []


def parse_listing(html: str, board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse one official listing page without applying category or date filters."""
    soup = BeautifulSoup(html, "html.parser")
    records: list[dict[str, Any]] = []
    for row in soup.select("table.tabla tr.clickable"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        cells = row.find_all("td", recursive=False)
        if link is None or len(cells) < 3:
            continue
        url = urljoin(board_url, link.get("href", ""))
        if urlparse(url).hostname != HOST:
            continue
        title = cells[2].get_text(" ", strip=True)
        if not title:
            continue
        dates = _DATE.findall(cells[1].get_text(" ", strip=True))
        notice_id = re.search(r"[?&]id=(\d+)", url)
        if not notice_id:
            continue
        record: dict[str, Any] = {
            "id": f"bera-sedipualba-{notice_id.group(1)}",
            "fuente": "sedipualba_bera",
            "sede": HOST,
            "documento_id": notice_id.group(1),
            "url": url,
            "titulo": title,
        }
        if dates:
            record["fecha_publicacion"] = _iso(dates[0])
        if len(dates) > 1:
            record["fecha_fin"] = _iso(dates[1])
        records.append(record)
    return records


def parse_rss(xml: bytes | str) -> list[dict[str, Any]]:
    """Parse Bera's official RSS syndication list."""
    root = ElementTree.fromstring(xml)
    records: list[dict[str, Any]] = []
    for item in root.findall(".//item"):
        url = item.findtext("link") or ""
        if urlparse(url).hostname != HOST:
            continue
        notice_id = re.search(r"[?&]id=(\d+)", url)
        title = item.findtext("title") or ""
        if not notice_id or not title:
            continue
        record: dict[str, Any] = {
            "id": f"bera-sedipualba-{notice_id.group(1)}",
            "fuente": "sedipualba_bera",
            "sede": HOST,
            "documento_id": notice_id.group(1),
            "url": url,
            "titulo": title.strip(),
        }
        pub_date = item.findtext("pubDate")
        if pub_date:
            try:
                record["fecha_publicacion"] = parsedate_to_datetime(pub_date).date().isoformat()
            except (TypeError, ValueError, OverflowError):
                pass
        description = item.findtext("description")
        if description and description.strip():
            record["descripcion"] = description.strip()
        records.append(record)
    return records


def parse_detail(html: str, record: dict[str, Any]) -> dict[str, Any]:
    """Add detail-page metadata and attachments when the source exposes them."""
    soup = BeautifulSoup(html, "html.parser")
    result = dict(record)
    code = soup.select_one('[id$="lblCodigo"]')
    if code:
        match = re.search(r"(\d+)", code.get_text(" ", strip=True))
        if match:
            result["documento_id"] = match.group(1)
    stamp = soup.select_one('[id$="lblFechaHoraSello"]')
    if stamp:
        match = _DATE.search(stamp.get_text(" ", strip=True))
        if match:
            result["fecha_publicacion"] = _iso(match.group(0))
    docs: list[dict[str, str]] = []
    for item in soup.select(".adjunto"):
        title_node = item.select_one(".adjunto-titulo")
        title = title_node.get_text(" ", strip=True) if title_node else item.get_text(" ", strip=True)
        url = item.get("data-clickable-url")
        if not url:
            child = item.select_one("a[href]")
            url = child.get("href") if child else None
        if title and url:
            absolute = urljoin(record["url"], url)
            if urlparse(absolute).scheme in {"http", "https"}:
                docs.append({"titulo": title, "url": absolute})
    if docs:
        result["adjuntos"] = docs
    return result


def parse_siun_instrument(instrument: dict[str, Any]) -> dict[str, Any]:
    """Normalize one SIUN planning instrument while preserving its raw stages."""
    instrument_id = str(instrument["idInstrumento"])
    phases = []
    for step in instrument.get("tramites") or []:
        phase = step.get("fase") or {}
        resolution = step.get("resolucion") or {}
        item: dict[str, Any] = {
            "fecha": _iso((step.get("fecha") or "")[:10].replace("-", "/")),
            "fase": phase.get("denominacion"),
            "resolucion": resolution.get("denominacion"),
            "descripcion": step.get("descripcion") or None,
        }
        if step.get("numBon") is not None:
            item["numero_bon"] = step["numBon"]
        if step.get("numAnuncio") is not None:
            item["numero_anuncio_bon"] = step["numAnuncio"]
        if step.get("rutaFichero"):
            item["url"] = step["rutaFichero"]
        phases.append(item)
    phases.sort(key=lambda item: item.get("fecha") or "")
    docs = [
        {"titulo": doc.get("denominacion") or "Documento SIUN", "url": doc["rutaFichero"]}
        for doc in instrument.get("instrumentosDocumentos") or []
        if doc.get("rutaFichero")
    ]
    municipality_names = sorted({
        str(value.get("denominacion", "")).strip()
        for value in instrument.get("municipios") or [] if value.get("denominacion")
    })
    result: dict[str, Any] = {
        "id": f"bera-siun-{instrument_id}",
        "municipio": "Bera",
        "codigo_ine": "31250",
        "titulo": instrument.get("denominacion") or "",
        "tipo": "planeamiento_urbanistico",
        "tipo_instrumento": instrument.get("tipoInstrumento"),
        "fecha_aprob": _iso((instrument.get("fechaDefinitiva") or "")[:10].replace("-", "/")),
        "url": SIUN_BASE + f"Index.html#/instrumento/{instrument_id}",
        "source": "ayuntamiento",
        "origen": "SIUN_instrumentos_planeamiento",
        "municipios_afectados": municipality_names,
        "vigente": instrument.get("vigencia"),
        "anulado": instrument.get("anulado"),
        "extinguido": instrument.get("extinguido"),
        "fases": phases,
        "documentos": docs,
        "publication_ready": False,
        "geometry_status": "unavailable",
    }
    if instrument.get("numExpediente"):
        result["expediente"] = instrument["numExpediente"]
    if instrument.get("descripcion"):
        result["descripcion"] = instrument["descripcion"]
    return result


def fetch_siun_instruments(*, session: requests.Session | None = None) -> list[dict[str, Any]]:
    """Fetch every SIUN planning record associated with Bera, with no year filter."""
    client = session or requests.Session()
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    payload = {"municipios": [250], "entidadesPoblacion": [], "tiposInstrumento": []}
    first = client.post(
        SIUN_BASE + "api/Instrumentos/PG/default/false/0/100", json=payload,
        timeout=45, headers=headers,
    )
    first.raise_for_status()
    data = first.json()
    page_info = data.get("pagedInfo") or {}
    total_pages = int(page_info.get("totalPages") or 1)
    if total_pages < 1 or total_pages > 100:
        raise ValueError(f"SIUN devolvió un número de páginas inesperado: {total_pages}")
    instruments = list(data.get("currentPage") or [])
    for page in range(1, total_pages):
        response = client.post(
            SIUN_BASE + f"api/Instrumentos/PG/default/false/{page * 100}/100",
            json=payload, timeout=45, headers=headers,
        )
        response.raise_for_status()
        instruments.extend(response.json().get("currentPage") or [])
    if len(instruments) != int(page_info.get("totalElements") or len(instruments)):
        raise ValueError("La lista de instrumentos SIUN quedó incompleta")
    return instruments


def collect_pages(fetch_page: Callable[[int], str], *, max_pages: int = 100) -> tuple[list[dict[str, Any]], int, bool]:
    """Collect every exposed list page; return rows, pages visited and truncation."""
    first = fetch_page(0)
    options = _page_options(first)
    if not options:
        raise ValueError("El tablón no expone el selector de páginas esperado")
    if not parse_listing(first) and not re.search(
        r"no hay anuncios|no se han encontrado anuncios|sin anuncios|ez dago iragarkirik|ez da iragarkirik aurkitu",
        BeautifulSoup(first, "html.parser").get_text(" ", strip=True), re.I,
    ):
        raise ValueError("El tablón no muestra anuncios ni confirma oficialmente que esté vacío")
    pages = min(len(options), max_pages)
    rows: dict[str, dict[str, Any]] = {}
    truncated = len(options) > max_pages
    for index in range(pages):
        try:
            html = first if index == 0 else fetch_page(index)
            parsed = parse_listing(html)
            if index and parsed and all(item["id"] in rows for item in parsed):
                # Repeated page content means the page control did not advance.
                truncated = True
                break
            for item in parsed:
                rows.setdefault(item["id"], item)
        except Exception:
            if index == 0:
                raise
            truncated = True
            break
    return list(rows.values()), min(pages, index + 1), truncated


@dataclass
class _PageReader:
    session: requests.Session
    board_url: str

    def __call__(self, page_index: int) -> str:
        parsed = urlparse(self.board_url)
        url = self.board_url if parsed.path.rstrip("/").endswith("default.aspx") else urljoin(self.board_url, "default.aspx")
        response = self.session.get(url, timeout=35, headers={"User-Agent": USER_AGENT}) if page_index == 0 else None
        if page_index == 0:
            response.raise_for_status()
            self.initial_html = response.text
            return response.text
        initial = getattr(self, "initial_html", None)
        if initial is None:
            raise RuntimeError("No se cargó la primera página del tablón")
        soup = BeautifulSoup(initial, "html.parser")
        form = soup.select_one("form")
        selector = soup.select_one('select[name$="ddlPaginaAnuncios"]')
        if form is None or selector is None:
            raise RuntimeError("Falta el formulario de paginación del tablón")
        data: dict[str, str] = {}
        for control in form.select("input[name]"):
            if control.get("type") in {"submit", "button", "image"}:
                continue
            data[control["name"]] = control.get("value", "")
        for select in form.select("select[name]"):
            selected = select.select_one("option[selected]") or select.select_one("option")
            data[select["name"]] = selected.get("value", "") if selected else ""
        options = [opt.get("value", "") for opt in selector.select("option")]
        if page_index >= len(options):
            raise RuntimeError("Índice de página fuera de rango")
        data[selector["name"]] = options[page_index]
        data["__EVENTTARGET"] = selector["name"]
        data["__EVENTARGUMENT"] = ""
        response = self.session.post(
            url, data=data, timeout=35,
            headers={"User-Agent": USER_AGENT, "Referer": url, "Origin": f"https://{HOST}"},
        )
        response.raise_for_status()
        return response.text


class BeraAyuntamientoAdapter(AyuntamientoAdapter):
    """Public read-only adapter for Bera's electronic municipal notice board."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != HOST:
            raise ValueError(f"URL de tablón no oficial: {board_url}")
        session = requests.Session()
        records: list[dict[str, Any]] = []
        pages = 0
        truncated = False
        errors: list[str] = []
        try:
            active_reader = _PageReader(session, board_url)
            active, active_pages, active_truncated = collect_pages(active_reader)
            records.extend(active)
            pages += active_pages
            truncated = truncated or active_truncated
        except Exception as exc:
            errors.append(f"tablón vigente: {type(exc).__name__}: {exc}")
            truncated = True
        # Sedipualba exposes a separate public historical archive at pub=false.
        # It is a dedicated archive for this municipality, so include all years.
        archive_url = urljoin(board_url, "default.aspx") + "?pub=false"
        archived: list[dict[str, Any]] = []
        try:
            archive_reader = _PageReader(session, archive_url)
            archived, archive_pages, archive_truncated = collect_pages(archive_reader)
            pages += archive_pages
            truncated = truncated or archive_truncated
        except Exception as exc:
            errors.append(f"histórico público: {type(exc).__name__}: {exc}")
            truncated = True
        by_id = {record["id"]: record for record in records}
        for record in archived:
            by_id.setdefault(record["id"], record)
        records = list(by_id.values())
        try:
            rss_response = session.get(
                urljoin(board_url, "tablon_rss.aspx"), timeout=35,
                headers={"User-Agent": USER_AGENT},
            )
            rss_response.raise_for_status()
            for record in parse_rss(rss_response.content):
                if record["id"] not in by_id:
                    by_id[record["id"]] = record
            records = list(by_id.values())
        except Exception as exc:
            errors.append(f"RSS oficial: {type(exc).__name__}: {exc}")
            truncated = True
        if not records and errors:
            raise RuntimeError("; ".join(errors))
        details: list[dict[str, Any]] = []
        for record in records:
            try:
                response = session.get(record["url"], timeout=35, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                details.append(parse_detail(response.text, record))
            except Exception:
                details.append(record)
                truncated = True
        return BoardResult(board_url=board_url, anuncios=details, clicks=pages, truncated=truncated)

    def backfill_proyectos(self, out_jsonl):
        session = requests.Session()
        records = []
        for summary in fetch_siun_instruments(session=session):
            response = session.get(
                SIUN_BASE + f"api/Instrumentos/{summary['idInstrumento']}",
                timeout=45, headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
            )
            response.raise_for_status()
            records.append(parse_siun_instrument(response.json()))
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {"count": len(records), "written": len(records), "publication_ready": False, "coverage": "all_SIUN_instruments_for_Bera"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)

    # This municipality's requested normal-project feed is not verified; the
    # pipeline keeps those optional outputs disabled in its manifest.
    def backfill_licencias(self, out_jsonl):
        raise NotImplementedError

    def update_licencias(self, out_jsonl, state_path):
        raise NotImplementedError

