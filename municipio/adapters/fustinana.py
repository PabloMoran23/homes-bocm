"""Public Sedipualba board/archive reader and Navarra planning inventory."""
from __future__ import annotations

import io
import json
import re
import struct
import time
import zipfile
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://fustinana.sedipualba.es/tablondeanuncios/default.aspx"
ARCHIVE = BOARD + "?pub=false"
PLANNING_ZIP = "https://idena.navarra.es/descargas/INFOTU_Pol_PlanUrbMun.zip"
PLANNING_SOURCE = "https://datos.gob.es/es/catalogo/a15002917-inventario-de-planeamiento-urbanistico-municipal-vigente1"
USER_AGENT = "homes-municipio-fustinana/1.0"
DATE_RE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
MAX_ARCHIVE_PAGES = 100


def _iso(value: str | None) -> str | None:
    match = DATE_RE.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_notice_list(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse one official current or retired notices list page."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.tabla")
    if table is None:
        raise ValueError(f"No se encuentra la tabla oficial de anuncios: {page_url}")
    rows: list[dict[str, Any]] = []
    for row in table.select("tr"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if link is None:
            continue
        target = urljoin(page_url, link.get("href", ""))
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.hostname != "fustinana.sedipualba.es":
            continue
        cells = row.find_all("td", recursive=False)
        if len(cells) < 3:
            continue
        date_text = cells[1].get_text(" ", strip=True)
        dates = [_iso(match.group(0)) for match in DATE_RE.finditer(date_text)]
        dates = [value for value in dates if value]
        title = cells[2].get_text(" ", strip=True)
        notice_id = re.search(r"[?&]id=(\d+)", target)
        if not title or not notice_id:
            continue
        rows.append({
            "id": f"fustinana-sedipualba-{notice_id.group(1)}",
            "fuente": "sedipualba",
            "documento_id": notice_id.group(1),
            "url": target,
            "titulo": title,
            "fecha_publicacion": dates[0] if dates else None,
            "fecha_fin": dates[1] if len(dates) > 1 else None,
        })

    page_select = soup.select_one('select[name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"]')
    page_values = [option.get("value", "") for option in page_select.select("option")] if page_select else []
    return rows, page_values


def _detail_metadata(page: str, notice: dict[str, Any], session: requests.Session) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    heading = soup.select_one("h2")
    title = heading.get_text(" ", strip=True) if heading else notice["titulo"]
    body_text = soup.get_text(" ", strip=True)
    exposed = re.search(r"Expuesto actualmente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})", body_text, re.I)
    if exposed:
        notice["fecha_publicacion"] = _iso(exposed.group(1))
    code = soup.select_one('[id$="lblCodigo"]')
    if code:
        code_match = re.search(r"(\d+)", code.get_text(" ", strip=True))
        if code_match:
            notice["codigo_anuncio"] = code_match.group(1)
        description_block = code.find_next_sibling("div")
        description = description_block.get_text(" ", strip=True) if description_block else ""
        if description:
            notice["descripcion"] = description
    notice["titulo"] = title
    notice["adjuntos"] = []
    for anchor in soup.select('a[href*="/tablondeanuncios/documento.aspx"]'):
        href = urljoin(notice["url"], anchor.get("href", ""))
        if urlparse(href).hostname != "fustinana.sedipualba.es":
            continue
        # Sedipualba exposes attachment labels as image alt text on these links.
        container = anchor.find_parent(class_="adjunto")
        title_element = container.select_one(".adjunto-titulo") if container else None
        label = title_element.get_text(" ", strip=True) if title_element else anchor.get_text(" ", strip=True)
        if not label and anchor.find("img"):
            label = anchor.find("img").get("alt", "")
        notice["adjuntos"].append({"titulo": label or None, "url": href})
    notice["adjuntos"].sort(key=lambda row: row["url"])
    return notice


def _post_archive_page(
    session: requests.Session, html: str, page_url: str, value: str, headers: dict[str, str]
) -> str:
    soup = BeautifulSoup(html, "html.parser")
    form = soup.select_one("form")
    if form is None:
        raise ValueError("El archivo de anuncios no contiene el formulario de paginación")
    data = {field.get("name"): field.get("value", "") for field in form.select('input[type="hidden"][name]')}
    data["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"] = value
    data["__EVENTTARGET"] = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
    data["__EVENTARGUMENT"] = ""
    response = session.post(page_url, data=data, headers={**headers, "Referer": page_url}, timeout=35)
    response.raise_for_status()
    return response.text


def read_public_boards(
    board_url: str,
    *,
    session: requests.Session | None = None,
    delay_s: float = 0.12,
    max_pages: int = MAX_ARCHIVE_PAGES,
) -> BoardResult:
    """Return the deduplicated union of current notices and every archive page.

    The retired archive's ASP.NET dropdown requires a session-bound postback;
    page values are discovered from the official response, not guessed.
    """
    if urlparse(board_url).hostname != "fustinana.sedipualba.es":
        raise ValueError("board_url debe pertenecer a la sede oficial de Fustiñana")
    client = session or requests.Session()
    headers = {"User-Agent": USER_AGENT}
    pages_visited = 0
    truncated = False
    by_id: dict[str, dict[str, Any]] = {}
    list_pages: list[tuple[str, str]] = []
    for list_url in (board_url, ARCHIVE):
        response = client.get(list_url, headers=headers, timeout=35)
        response.raise_for_status()
        html = response.text
        pages_visited += 1
        parsed_rows, page_values = parse_notice_list(html, list_url)
        for row in parsed_rows:
            by_id.setdefault(row["id"], row)
        if list_url != ARCHIVE:
            list_pages.append((list_url, html))
            continue
        if not page_values:
            # The current board intentionally has no page selector. The retired
            # archive must expose one to confirm its complete extent.
            truncated = True
            continue
        if len(page_values) > max_pages:
            page_values = page_values[:max_pages]
            truncated = True
        for value in page_values[1:]:
            if delay_s:
                time.sleep(delay_s)
            try:
                html = _post_archive_page(client, html, list_url, value, headers)
                pages_visited += 1
                parsed_rows, _ = parse_notice_list(html, list_url)
                previous_count = len(by_id)
                for row in parsed_rows:
                    by_id.setdefault(row["id"], row)
                if parsed_rows and len(by_id) == previous_count:
                    truncated = True
                    break
            except (OSError, requests.RequestException, ValueError):
                truncated = True
                break

    # Enrich every captured list row from its public notice page. A failed
    # detail is retained with list metadata and marks the result incomplete.
    for index, notice in enumerate(by_id.values()):
        if delay_s and index:
            time.sleep(delay_s)
        try:
            response = client.get(notice["url"], headers=headers, timeout=35)
            response.raise_for_status()
            _detail_metadata(response.text, notice, client)
        except (OSError, requests.RequestException):
            notice.setdefault("adjuntos", [])
            truncated = True
    return BoardResult(
        board_url=board_url,
        anuncios=list(by_id.values()),
        clicks=max(0, pages_visited - 2),
        truncated=truncated,
    )


def parse_dbf_records(dbf: bytes) -> list[dict[str, str]]:
    """Read the dBASE III table from Navarra's public shapefile ZIP."""
    if len(dbf) < 33:
        raise ValueError("DBF de inventario demasiado corto")
    count = struct.unpack_from("<I", dbf, 4)[0]
    header_len = struct.unpack_from("<H", dbf, 8)[0]
    record_len = struct.unpack_from("<H", dbf, 10)[0]
    fields: list[tuple[str, int]] = []
    offset = 32
    while offset < header_len and dbf[offset] != 0x0D:
        descriptor = dbf[offset:offset + 32]
        name = descriptor[:11].split(b"\0", 1)[0].decode("ascii")
        fields.append((name, descriptor[16]))
        offset += 32
    records: list[dict[str, str]] = []
    for index in range(count):
        start = header_len + index * record_len
        raw = dbf[start:start + record_len]
        if len(raw) != record_len or raw[:1] == b"*":
            continue
        cursor = 1
        values: dict[str, str] = {}
        for name, width in fields:
            values[name] = raw[cursor:cursor + width].decode("latin-1").strip()
            cursor += width
        records.append(values)
    return records


def parse_planning_inventory(zip_bytes: bytes) -> list[dict[str, Any]]:
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        dbf_name = next((name for name in archive.namelist() if name.lower().endswith(".dbf")), None)
        if dbf_name is None:
            raise ValueError("El ZIP oficial no incluye la tabla DBF")
        records = parse_dbf_records(archive.read(dbf_name))
    matches = [
        record for record in records
        if record.get("CMUNICIPIO", "").lstrip("0") == "108"
        and record.get("MUNICIPIO", "").casefold() == "fustiñana"
    ]
    if len(matches) != 1:
        raise ValueError(f"Se esperaba una fila de planeamiento para Fustiñana; se encontraron {len(matches)}")
    source = matches[0]
    si_un = source.get("URLSIUN", "")
    bon_url = source.get("URLBON", "")
    if not si_un.startswith("https://"):
        raise ValueError("La ficha de planeamiento oficial no contiene URLSIUN HTTPS")
    if bon_url.startswith("http://"):
        bon_url = "https://" + bon_url[len("http://"):]
    if not bon_url.startswith("https://"):
        bon_url = None
    begin_life = _iso(source.get("BEGINLIFE"))
    # The DBF uses d/m/Y for its inventory insertion date.
    if begin_life is None:
        match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", source.get("BEGINLIFE", ""))
        if match:
            day, month, year = (int(value) for value in match.groups())
            try:
                begin_life = date(year, month, day).isoformat()
            except ValueError:
                pass
    url = si_un
    return [{
        "id": "fustinana-plan-inventario-" + source["FEATURE"],
        "municipio": "Fustiñana",
        "codigo_ine": "31108",
        "titulo": "Plan General Municipal vigente de Fustiñana",
        "tipo": source["INSTRUMENT"],
        "url": url,
        "url_documento": url,
        "url_publicacion": bon_url,
        "source": "gobierno_navarra",
        "origen": "inventario_planeamiento_vigente",
        "inventario_url": PLANNING_SOURCE,
        "fecha": None,
        "fecha_publicacion": None,
        "fecha_registro_inventario": begin_life,
        "fase": None,
        "publication_ready": False,
        "geometry_status": "El registro ofrece la ficha y publicación del plan; no se asigna geometría de expediente.",
    }]


class FustinanaAyuntamientoAdapter(AyuntamientoAdapter):
    """Fustiñana's all-topic municipal notice reader and planning feed."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://fustinana.sedipualba.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_public_boards(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.12)),
            max_pages=int(self.config.get("max_archive_pages", MAX_ARCHIVE_PAGES)),
        )

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_ZIP, headers={"User-Agent": USER_AGENT}, timeout=60)
        response.raise_for_status()
        rows = parse_planning_inventory(response.content)
        self._write_jsonl(out_jsonl, rows)
        return {"status": "ok", "rows": len(rows), "source": PLANNING_ZIP, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write_jsonl(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
