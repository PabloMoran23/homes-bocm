"""Capture the official Artajona municipal notice board and its public archive."""
from __future__ import annotations

import json
import re
import time
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sedeelectronica.artajona.net/tablondeanuncios/default.aspx"
ARCHIVE_URL = BOARD_URL + "?pub=false"
HOST = "sedeelectronica.artajona.net"
PAGE_SELECT = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
_DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_NOTICE = re.compile(r"^/tablondeanuncios/anuncio\.aspx$")
_DOC = re.compile(r"^/tablondeanuncios/documento\.aspx$")
SIUN_API = "https://administracionelectronica.navarra.es/SIUN_Consulta/api"
SIUN_HOME = "https://administracionelectronica.navarra.es/SIUN_Consulta/Index.html#/instrumento/"


def _iso(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_notice_list(page: str, page_url: str = ARCHIVE_URL) -> list[dict[str, Any]]:
    """Parse one official archive page, without subject or date filtering."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for row in soup.select("table.gridview tbody tr"):
        link = row.select_one('a[href*="/tablondeanuncios/anuncio.aspx?id="]')
        cells = row.find_all("td", recursive=False)
        if not link or len(cells) < 3:
            continue
        target = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(target)
        if parsed.hostname != HOST or not _NOTICE.fullmatch(parsed.path):
            continue
        notice_id = parsed.query and re.search(r"(?:^|&)id=(\d+)(?:&|$)", parsed.query)
        if not notice_id:
            continue
        source_id = notice_id.group(1)
        date_text = " ".join(cells[1].get_text(" ", strip=True).split())
        date_values = [f"{d}/{m}/{y}" for d, m, y in _DATE.findall(date_text)]
        title = " ".join(cells[2].get_text(" ", strip=True).split())
        if not title:
            title = " ".join((link.get("title") or "").split())
        if not title:
            continue
        canonical = f"https://{HOST}/tablondeanuncios/anuncio.aspx?id={source_id}"
        records.setdefault(source_id, {
            "id": "artajona-sedipualba-" + source_id,
            "fuente": "sedipualba",
            "sede": HOST,
            "documento_id": source_id,
            "url": canonical,
            "url_listado": page_url,
            "titulo": title,
            "fecha_publicacion": _iso(date_values[0]) if date_values else None,
            "fecha_fin": _iso(date_values[1]) if len(date_values) > 1 else None,
        })
    return list(records.values())


def archive_page_count(page: str) -> int:
    soup = BeautifulSoup(page, "html.parser")
    select = soup.find("select", attrs={"name": PAGE_SELECT})
    if select is None:
        raise ValueError("El archivo de anuncios no expone el selector de páginas")
    values = [o.get("value", "") for o in select.select("option")]
    indices = [int(value) for value in values if value.isdigit()]
    if not indices or indices != list(range(len(indices))):
        raise ValueError("El paginador del archivo no es continuo o está vacío")
    return len(indices)


def collect_archive_pages(first_page: str, load_page: Callable[[int, str], str]) -> tuple[list[tuple[int, str]], bool]:
    """Load every advertised page. Return (pages, truncated) on later failures."""
    total = archive_page_count(first_page)
    pages = [(0, first_page)]
    current = first_page
    for index in range(1, total):
        try:
            current = load_page(index, current)
        except Exception:  # noqa: BLE001 - keep already captured pages, mark partial
            return pages, True
        if archive_page_count(current) != total:
            return pages, True
        selected = BeautifulSoup(current, "html.parser").select_one(
            f'select[name="{PAGE_SELECT}"] option[selected]'
        )
        if selected is None or selected.get("value") != str(index):
            return pages, True
        pages.append((index, current))
    return pages, False


def _post_page(session: requests.Session, url: str, page: str, index: int, timeout: float) -> str:
    soup = BeautifulSoup(page, "html.parser")
    form = soup.find("form")
    if form is None or urlparse(urljoin(url, form.get("action") or url)).hostname != HOST:
        raise ValueError("No se encontró el formulario oficial de paginación")
    data = {field.get("name"): field.get("value", "") for field in soup.select('input[type="hidden"][name]')}
    data.update({
        "__EVENTTARGET": PAGE_SELECT,
        "__EVENTARGUMENT": "",
        PAGE_SELECT: str(index),
    })
    # Keep the all-years and all-subjects selections; pagination must not filter.
    for name in ("ctl00$ctl00$cphM$cph$ddlAño", "ctl00$ctl00$cphM$cph$ddlArea"):
        select = soup.find("select", attrs={"name": name})
        selected = select.select_one("option[selected]") if select else None
        data[name] = selected.get("value", "") if selected else ""
    response = session.post(url, data=data, timeout=timeout)
    response.raise_for_status()
    if urlparse(response.url).hostname != HOST:
        raise ValueError("La paginación redirigió fuera de la sede oficial")
    return response.text


def _notice_metadata(page: str, notice: dict[str, Any], page_url: str) -> tuple[dict[str, Any], list[str]]:
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.get_text(" ", strip=True).split())
    if notice["documento_id"] not in text or notice["titulo"].casefold() not in text.casefold():
        raise ValueError(f"El detalle no coincide con el anuncio {notice['documento_id']}")
    metadata: dict[str, Any] = {}
    # The template h1 always says "Tablón de anuncios"; the notice itself is h2.
    title = soup.find("h2") or soup.select_one(".tituloAnuncio, #ctl00_ctl00_cphM_cph_lblTitulo") or soup.find("h1")
    if title and title.get_text(" ", strip=True):
        metadata["titulo"] = " ".join(title.get_text(" ", strip=True).split())
    # Keep only explicitly displayed publication seal data. List dates remain
    # the exposure dates; a seal date is separately represented in raw metadata.
    seal = re.search(r"Sello de tiempo\s+(\d{2}/\d{2}/\d{4}(?:\s+\d{2}:\d{2})?)", text, re.I)
    if seal:
        parts = seal.group(1).split()
        day, month, year = (int(value) for value in parts[0].split("/"))
        metadata["sello_tiempo"] = date(year, month, day).isoformat() + ("T" + parts[1] if len(parts) > 1 else "")
    expediente = re.search(
        r"\b(?:N[úu]mero de expediente|Código de expediente|Expediente)\s*[:#]\s*([\w./-]+)",
        text,
        re.I,
    )
    if expediente:
        metadata["expediente"] = expediente.group(1)
    docs: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        target = urljoin(page_url, anchor.get("href", ""))
        parsed = urlparse(target)
        if parsed.hostname != HOST or not _DOC.fullmatch(parsed.path):
            continue
        query = dict(part.split("=", 1) for part in parsed.query.split("&") if "=" in part)
        document_id = query.get("id")
        if not document_id or not document_id.isdigit():
            continue
        label = " ".join(anchor.get_text(" ", strip=True).split())
        docs.setdefault(document_id, {
            "id": document_id,
            "titulo": label or notice["titulo"],
            "url": f"https://{HOST}/tablondeanuncios/documento.aspx?id={document_id}&modo=guardar",
        })
    if docs:
        metadata["adjuntos"] = list(docs.values())
    # The official page exposes a publication code; preserve it even when the
    # displayed title is the only notice content available.
    if "Código de anuncio:" in text:
        metadata["codigo_anuncio"] = notice["documento_id"]
    return metadata, list(docs)


def parse_siun_project(summary: dict[str, Any], detail: dict[str, Any]) -> dict[str, Any]:
    """Normalize one SIUN municipal planning instrument without invented data."""
    instrument_id = str(summary.get("idInstrumento") or detail.get("idInstrumento") or "")
    if not instrument_id.isdigit() or str(detail.get("idInstrumento")) != instrument_id:
        raise ValueError("El detalle SIUN no coincide con el identificador de instrumento")
    municipalities = summary.get("municipios") or []
    if not any("ARTAJONA" in str(item.get("denominacion", "")).upper() for item in municipalities):
        raise ValueError(f"El instrumento SIUN {instrument_id} no corresponde a Artajona")
    approved = str(detail.get("fechaDefinitiva") or summary.get("fechaDefinitiva") or "")[:10] or None
    if approved and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", approved):
        approved = None
    documents = []
    for document in detail.get("instrumentosDocumentos") or []:
        url = str(document.get("rutaFichero") or "")
        if urlparse(url).scheme not in ("http", "https") or not urlparse(url).netloc:
            continue
        documents.append({
            "id": str(document.get("idDocumento") or ""),
            "titulo": str(document.get("denominacion") or ""),
            "url": url,
            "tipo_documento": document.get("idTipoDocumento"),
            "escala": document.get("escala"),
        })
    procedures = sorted(
        detail.get("tramites") or [],
        key=lambda item: (str(item.get("fecha") or ""), str(item.get("idTramite") or "")),
    )
    latest = procedures[-1] if procedures else {}
    phase = latest.get("fase") or {}
    resolution = latest.get("resolucion") or {}
    return {
        "id": f"artajona-siun-{instrument_id}",
        "municipio": "Artajona",
        "codigo_ine": "31038",
        "titulo": str(summary.get("denominacion") or detail.get("denominacion") or "").strip(),
        "tipo": str(summary.get("tipoInstrumento") or "planeamiento urbanístico municipal"),
        "fase": " — ".join(str(value) for value in (phase.get("denominacion"), resolution.get("denominacion")) if value) or None,
        "fecha": None,
        "fecha_aprob": approved,
        "fecha_publicacion": None,
        "expediente": detail.get("numExpediente"),
        "descripcion": detail.get("descripcion"),
        "url": SIUN_HOME + instrument_id,
        "url_api": f"{SIUN_API}/Instrumentos/{instrument_id}",
        "source": "ayuntamiento",
        "origen": "SIUN_Gobierno_de_Navarra",
        "siun_id": instrument_id,
        "vigente": detail.get("vigencia"),
        "anulado": detail.get("anulado"),
        "extinguido": detail.get("extinguido"),
        "procedimientos": [{
            "fecha": str(item.get("fecha") or "")[:10] or None,
            "fase": (item.get("fase") or {}).get("denominacion"),
            "resolucion": (item.get("resolucion") or {}).get("denominacion"),
            "boletin_numero": item.get("numBon"),
            "anuncio_numero": item.get("numAnuncio"),
            "descripcion": item.get("descripcion"),
        } for item in procedures],
        "documentos": documents,
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "SIUN provides instrument documents but no verified parcel geometry in this capture",
    }


class ArtajonaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sedeelectronica.artajona.net")

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != HOST or urlparse(board_url).path not in (
            "/tablondeanuncios/default.aspx", "/tablondeanuncios/"
        ):
            raise ValueError("board_url no pertenece al tablón oficial de Artajona")
        session = requests.Session()
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-anuncios/1.0")}
        timeout = float(self.config.get("timeout", 30))
        evidence = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None
        if evidence:
            evidence.mkdir(parents=True, exist_ok=True)
            source_dir = evidence / "source"
            source_dir.mkdir(exist_ok=True)
        else:
            source_dir = None

        def save(name: str, body: str) -> None:
            if source_dir:
                (source_dir / name).write_text(body, encoding="utf-8")

        response = session.get(board_url, timeout=timeout, headers=headers)
        response.raise_for_status()
        if urlparse(response.url).hostname != HOST:
            raise ValueError("El tablón activo redirigió fuera de la sede oficial")
        active_html = response.text
        save("active.html", active_html)
        active_soup = BeautifulSoup(active_html, "html.parser")
        active_text = " ".join(active_soup.get_text(" ", strip=True).split()).casefold()
        active_rows = parse_notice_list(active_html, response.url)
        active_empty = "no se han encontrado anuncios" in active_text or "no hay anuncios" in active_text
        if not active_rows and not active_empty:
            raise ValueError("El tablón activo no confirma anuncios ni un estado vacío")

        time.sleep(float(self.config.get("request_delay_s", 0.05)))
        archive_response = session.get(ARCHIVE_URL, timeout=timeout, headers=headers)
        archive_response.raise_for_status()
        archive_html = archive_response.text
        if urlparse(archive_response.url).hostname != HOST:
            raise ValueError("El archivo redirigió fuera de la sede oficial")
        save("archive-page-0.html", archive_html)

        def load_page(index: int, previous: str) -> str:
            time.sleep(float(self.config.get("request_delay_s", 0.05)))
            body = _post_page(session, ARCHIVE_URL, previous, index, timeout)
            save(f"archive-page-{index}.html", body)
            return body

        pages, truncated = collect_archive_pages(archive_html, load_page)
        rows: dict[str, dict[str, Any]] = {item["id"]: item for item in active_rows}
        for index, body in pages:
            if source_dir and index == 0:
                pass
            for record in parse_notice_list(body, ARCHIVE_URL):
                rows.setdefault(record["id"], record)

        # Follow every public notice detail to discover its attachment list and
        # source metadata. A failed detail is retained as a partial source gap.
        for record in list(rows.values()):
            try:
                time.sleep(float(self.config.get("request_delay_s", 0.05)))
                detail_response = session.get(record["url"], timeout=timeout, headers=headers)
                detail_response.raise_for_status()
                if urlparse(detail_response.url).hostname != HOST:
                    raise ValueError("Detalle redirigió fuera de la sede oficial")
                metadata, _ = _notice_metadata(detail_response.text, record, detail_response.url)
                record.update(metadata)
                save(f"notice-{record['documento_id']}.html", detail_response.text)
            except Exception:  # noqa: BLE001 - preserve list record and expose gap
                truncated = True

        return BoardResult(
            board_url=board_url,
            anuncios=list(rows.values()),
            clicks=max(0, len(pages) - 1),
            truncated=truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "disabled" if not rows else "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        base = SIUN_API + "/Instrumentos/PG/default/false"
        municipality_id = int(self.config.get("siun_municipality_id", 38))
        if municipality_id != 38:
            raise ValueError("SIUN municipality ID mismatch for Artajona")
        filters = {
            "municipios": [municipality_id],
            "entidadesPoblacion": [],
            "tiposInstrumento": [],
            "aprobadoPosterior": False,
        }
        timeout = float(self.config.get("timeout", 30))
        delay = float(self.config.get("request_delay_s", 0.05))
        evidence = Path(self.config["evidence_dir"]) if self.config.get("evidence_dir") else None
        evidence_dir = evidence / "source" / "siun" if evidence else None
        if evidence_dir:
            evidence_dir.mkdir(parents=True, exist_ok=True)
        session = requests.Session()
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-anuncios/1.0")}
        page_size = 100
        first = session.post(f"{base}/0/{page_size}", json=filters, timeout=timeout, headers=headers)
        first.raise_for_status()
        payload = first.json()
        if evidence_dir:
            (evidence_dir / "projects-page-0.json").write_text(first.text, encoding="utf-8")
        info = payload.get("pagedInfo") or {}
        total = int(info.get("totalElements") or 0)
        pages = int(info.get("totalPages") or 0)
        if total <= 0 or pages <= 0:
            raise ValueError("SIUN no devolvió instrumentos públicos para Artajona")
        summaries = list(payload.get("currentPage") or [])
        if not summaries:
            raise ValueError("La primera página de SIUN no contiene instrumentos")
        for page_index in range(1, pages):
            time.sleep(delay)
            offset = page_index * page_size
            response = session.post(f"{base}/{offset}/{page_size}", json=filters, timeout=timeout, headers=headers)
            response.raise_for_status()
            page = response.json()
            if evidence_dir:
                (evidence_dir / f"projects-page-{page_index}.json").write_text(response.text, encoding="utf-8")
            summaries.extend(page.get("currentPage") or [])
        if len(summaries) != total:
            raise ValueError(f"SIUN paginó {len(summaries)} de {total} instrumentos; captura incompleta")
        rows = []
        for summary in summaries:
            instrument_id = summary.get("idInstrumento")
            if not str(instrument_id or "").isdigit():
                raise ValueError("SIUN devolvió un identificador de instrumento inválido")
            time.sleep(delay)
            response = session.get(f"{SIUN_API}/Instrumentos/{instrument_id}", timeout=timeout, headers=headers)
            response.raise_for_status()
            detail = response.json()
            if evidence_dir:
                (evidence_dir / f"instrument-{instrument_id}.json").write_text(response.text, encoding="utf-8")
            rows.append(parse_siun_project(summary, detail))
        if len({row["id"] for row in rows}) != len(rows):
            raise ValueError("SIUN devolvió identificadores duplicados")
        result = self._write(out_jsonl, rows)
        return {**result, "source": SIUN_API, "pages": pages, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
