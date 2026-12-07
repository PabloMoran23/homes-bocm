"""Public G·TABLÓN reader for Cortes de Baza's Diputación hosted municipal board."""
from __future__ import annotations

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://moad.dipgra.es/moad/Gtablon_web-moad/index.htm?codOrganismo=TA053"
USER_AGENT = "homes-municipio-cortes-de-baza/1.0"
MAX_PAGES = 100


def _iso_date(raw: str | None) -> str | None:
    if not raw:
        return None
    match = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", raw)
    if not match:
        return None
    day, month, year = (int(value) for value in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_board_page(page: str, source_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], int]:
    """Parse one result page and its declared page count from a G·TABLÓN response."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    tbody = soup.find(id="idBandejaAnuncios:j_id104:tb")
    if tbody:
        for row in tbody.select("tr.rich-table-row"):
            anchors = row.select("a[id]")
            number_link = next((a for a in anchors if a.get("id", "").endswith(":j_id112")), None)
            title_link = next((a for a in anchors if a.get("id", "").endswith(":j_id116")), None)
            number = number_link.get_text(" ", strip=True).replace("N.º", "").strip() if number_link else ""
            title = title_link.get_text(" ", strip=True) if title_link else ""
            if not number or not title:
                continue
            cells = [" ".join(cell.stripped_strings) for cell in row.select("td")]
            text = " ".join(row.stripped_strings)
            published_match = re.search(r"Publicado el\s+(\d{1,2}/\d{1,2}/\d{4})(?:\s+(\d{2}:\d{2}:\d{2}))?", text, re.I)
            end_match = re.search(r"Fecha fin el\s+(\d{1,2}/\d{1,2}/\d{4})(?:\s+(\d{2}:\d{2}:\d{2}))?", text, re.I)
            labels = [label.get_text(" ", strip=True) for label in row.select("label")]
            description = next((value for value in labels if value not in {"Publicado el", "Fecha fin el", "Descargar Documento", "Detalle Anuncio"}), None)
            doc_links = []
            for anchor in anchors:
                href = anchor.get("href", "")
                if href and href != "#" and not href.lower().startswith("javascript:"):
                    doc_links.append({"titulo": anchor.get_text(" ", strip=True) or "Documento", "url": urljoin(source_url, href)})
            identity = f"TA053|{number}"
            records.append({
                "id": "cortes-de-baza-tab-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
                "fuente": "gtablon_diputacion_granada",
                "tablon": "T.A. de Cortes de Baza",
                "documento_id": number,
                "url": source_url,
                "titulo": title,
                "fecha_publicacion": _iso_date(published_match.group(1)) if published_match else None,
                "fecha_fin": _iso_date(end_match.group(1)) if end_match else None,
                "descripcion": description,
                "expediente": None,
                "categoria": None,
                "procedimiento": None,
                "documentos": doc_links,
                "raw": {"numero_anuncio": number, "fecha_publicacion_hora": published_match.group(2) if published_match else None,
                        "fecha_fin_hora": end_match.group(2) if end_match else None},
            })

    page_count = 1
    pager = soup.find(id="idBandejaAnuncios:j_id104:ds_table")
    if pager:
        numbers = [int(value) for value in re.findall(r">\s*(\d+)\s*<", str(pager))]
        if numbers:
            page_count = max(numbers)
    return records, page_count


def _hidden_fields(form: Any) -> dict[str, str]:
    return {element.get("name"): element.get("value", "") for element in form.select('input[type="hidden"][name]')}


def _post_ajax(session: requests.Session, url: str, payload: dict[str, str], referer: str) -> str:
    response = session.post(url, data=payload, headers={
        "Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest",
        "Referer": referer, "User-Agent": USER_AGENT,
    }, timeout=40)
    response.raise_for_status()
    return response.text


def read_board(board_url: str, *, session: requests.Session | None = None, max_pages: int = MAX_PAGES) -> BoardResult:
    """Read every historic/current page from the T.A. board using its public JSF UI."""
    session = session or requests.Session()
    response = session.get(board_url, headers={"User-Agent": USER_AGENT}, timeout=40)
    response.raise_for_status()
    if not any(marker in response.text for marker in ("G·TABLÓN", "G&middot;TABL&Oacute;N", "G&#183;TABLÓN")):
        raise ValueError(f"La respuesta no parece el tablón oficial: {response.url}")
    referer = response.url
    advanced = _post_ajax(session, referer, {
        "j_id33": "j_id33", "j_id33:j_id35": "j_id33:j_id35", "javax.faces.ViewState": "j_id1",
        "AJAXREQUEST": "_viewRoot", "AJAX:EVENTS_COUNT": "1",
    }, referer)
    form = BeautifulSoup(advanced, "html.parser").find("form", id="idBandejaAnuncios")
    if not form:
        raise ValueError("El tablón no mostró los criterios de búsqueda")
    payload = _hidden_fields(form)
    current_month = datetime.now().strftime("%m/%Y")
    payload.update({
        "idBandejaAnuncios": "idBandejaAnuncios",
        "idBandejaAnuncios:j_id69": "", "idBandejaAnuncios:j_id71": "", "idBandejaAnuncios:j_id73": "",
        "idBandejaAnuncios:j_id79InputDate": "", "idBandejaAnuncios:j_id79InputCurrentDate": current_month,
        "idBandejaAnuncios:j_id81InputDate": "", "idBandejaAnuncios:j_id81InputCurrentDate": current_month,
        "idBandejaAnuncios:j_id85": "", "idBandejaAnuncios:j_id89": "on",
        "idBandejaAnuncios:j_id94": "idBandejaAnuncios:j_id94",
        "AJAXREQUEST": "_viewRoot", "AJAX:EVENTS_COUNT": "1",
    })
    result_page = _post_ajax(session, referer, payload, referer)
    rows, page_count = parse_board_page(result_page, board_url)
    if "Es obligatorio indicar algún parametro de búsqueda" in result_page:
        raise ValueError("La sede rechazó la búsqueda histórica sin criterios adicionales")
    # Do not advertise a complete empty snapshot unless the result panel explicitly
    # confirms an empty result set. A changed markup must preserve prior captures.
    if not rows and not re.search(r"No hay (?:ningún )?registro|No existen publicaciones|No se han encontrado", result_page, re.I):
        return BoardResult(board_url=board_url, anuncios=[], clicks=0, truncated=True)
    truncated = page_count > max_pages
    page_count = min(page_count, max_pages)
    seen = {record["id"] for record in rows}
    for page_number in range(2, page_count + 1):
        try:
            page_result = _post_ajax(session, referer, {
                "idBandejaAnuncios": "idBandejaAnuncios",
                "idBandejaAnuncios:j_id104:ds": str(page_number),
                "ajaxSingle": "idBandejaAnuncios:j_id104:ds",
                "AJAXREQUEST": "_viewRoot", "AJAX:EVENTS_COUNT": "1", "javax.faces.ViewState": "j_id1",
            }, referer)
        except requests.RequestException:
            truncated = True
            break
        page_rows, declared_pages = parse_board_page(page_result, board_url)
        if declared_pages > max_pages:
            truncated = True
        new = [record for record in page_rows if record["id"] not in seen]
        if not new:
            truncated = True
            break
        rows.extend(new)
        seen.update(record["id"] for record in new)
        if "Error" in BeautifulSoup(page_result, "html.parser").get_text(" ", strip=True) and not page_rows:
            truncated = True
            break
    return BoardResult(board_url=board_url, anuncios=rows, clicks=max(0, min(page_count, max_pages) - 1), truncated=truncated)


class CortesDeBazaAyuntamientoAdapter(AyuntamientoAdapter):
    """The municipal planning register is not exposed as a verified feed."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un inventario municipal fiable de planeamiento; la sede publica trámites de urbanismo, pero no un registro de instrumentos o expedientes."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias municipales concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
