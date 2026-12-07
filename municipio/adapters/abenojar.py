"""Reader for Abenójar's dedicated eTablón hosted by Diputación de Ciudad Real."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from xml.etree import ElementTree
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=104"
EMPLOYMENT_URL = "https://www.abenojar.es/ofertas-empleo"
MUNICIPAL_NEWS_URL = "https://www.abenojar.es/tablon-anuncios-ayto"
ORDINANCES_URL = "https://www.abenojar.es/ordenanzas"
MAX_PAGES = 100
DATE_RE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
EXPEDIENTE_RE = re.compile(r"\b(?:expediente|expte\.?|exp\.?)(?:\s*n[úu]m(?:ero)?\.?)?\s*[:#-]?\s*([A-Z0-9][A-Z0-9./_-]*)", re.I)


def _iso_dates(text: str) -> list[str]:
    out = []
    for day, month, year in DATE_RE.findall(text):
        try:
            value = date(int(year), int(month), int(day)).isoformat()
        except ValueError:
            continue
        if value not in out:
            out.append(value)
    return out


def parse_notices(page: str, page_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse all rows of one eTablón page, preserving its original metadata."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.find(id="j_id20:tabla_publicaciones")
    if table is None:
        # RichFaces AJAX responses can carry only the table's rendered fragment.
        table = soup.find("table", class_=re.compile(r"rich-table"))
    if table is None:
        return []
    headings = [cell.get_text(" ", strip=True).casefold() for cell in table.select("thead th")]
    rows: dict[str, dict[str, Any]] = {}
    for tr in table.select("tbody tr"):
        cells = tr.find_all("td", recursive=False)
        if not cells or len(cells) < 2:
            continue
        values = {headings[i]: cell for i, cell in enumerate(cells) if i < len(headings)}
        title_cell = values.get("título") or cells[0]
        title = title_cell.get_text(" ", strip=True)
        if not title:
            continue
        description = (values.get("descripción") or cells[1]).get_text(" ", strip=True)
        origin = values.get("origen").get_text(" ", strip=True) if values.get("origen") else ""
        category = values.get("categoría").get_text(" ", strip=True) if values.get("categoría") else ""
        validity = values.get("vigencia").get_text(" ", strip=True) if values.get("vigencia") else ""
        links = []
        for anchor in tr.select("a[href]"):
            href = urljoin(page_url, anchor["href"])
            item = {"titulo": anchor.get_text(" ", strip=True) or title, "url": href}
            if href not in [link["url"] for link in links]:
                links.append(item)
        document_url = links[0]["url"] if links else page_url
        identity = document_url if document_url != page_url else "|".join((title, origin, category, validity))
        stable_id = "abenojar-edict-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]
        dates = _iso_dates(validity)
        expediente_match = EXPEDIENTE_RE.search(title + " " + description)
        rec: dict[str, Any] = {
            "id": stable_id,
            "fuente": "etablon_dipucr_abenojar",
            "sede": "etablon.dipucr.es",
            "url": document_url,
            "fuente_url": page_url,
            "titulo": title,
            "descripcion": description or None,
            "origen": origin or None,
            "categoria": category or None,
            "vigencia": validity or None,
            "expediente": expediente_match.group(1) if expediente_match else None,
            "adjuntos": links[1:],
        }
        if dates:
            rec["fecha_inicio_exposicion"] = dates[0]
            if len(dates) > 1:
                rec["fecha_fin_exposicion"] = dates[1]
        rows.setdefault(stable_id, rec)
    return list(rows.values())


def _view_state(page: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    field = soup.find("input", attrs={"name": "javax.faces.ViewState"})
    return field.get("value") if field else None


def _ajax_page(response: str) -> str:
    """Unwrap the RichFaces partial response into the updated table/pager HTML."""
    if "ajax-response" not in response.casefold():
        return response
    try:
        root = ElementTree.fromstring(response)
    except ElementTree.ParseError:
        return response
    fragments = []
    view_state = None
    for node in root.iter():
        node_id = node.get("id", "")
        if node_id in {"j_id20:tabla_publicaciones", "j_id20:scroll", "j_id20:scroll_table"} and node.text:
            fragments.append(node.text)
        elif node_id == "javax.faces.ViewState" and node.text:
            view_state = node.text
    if not fragments:
        return response
    rendered = "<html><body>" + "".join(fragments)
    if view_state:
        rendered += f'<input type="hidden" name="javax.faces.ViewState" value="{view_state}" />'
    return rendered + "</body></html>"


def collect_pages(
    initial_page: str,
    fetch_next: Callable[[str, int], str],
    page_url: str,
    *,
    max_pages: int = MAX_PAGES,
) -> tuple[list[dict[str, Any]], bool, int]:
    """Follow each enabled next-page control and return records/gap/page count."""
    records: dict[str, dict[str, Any]] = {}
    seen: set[int] = set()
    page = initial_page
    visits = 0
    truncated = False
    while True:
        current, has_next = _pager_state(page)
        if current in seen or visits >= max_pages:
            truncated = True
            break
        seen.add(current)
        visits += 1
        for item in parse_notices(page, page_url):
            records.setdefault(item["id"], item)
        if not has_next:
            break
        try:
            next_page = fetch_next(page, current + 1)
        except (OSError, ValueError, requests.RequestException):
            truncated = True
            break
        next_current, _ = _pager_state(next_page)
        if next_current <= current and not parse_notices(next_page, page_url):
            truncated = True
            break
        page = next_page
    return list(records.values()), truncated, visits


def _stable_id(source: str, identity: str) -> str:
    return source + "-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]


def parse_employment_page(page: str, page_url: str = EMPLOYMENT_URL) -> list[dict[str, Any]]:
    """Parse the municipality's own employment-notice list and its documents."""
    soup = BeautifulSoup(page, "html.parser")
    blocks = [" ".join(block.get_text(" ", strip=True).split()) for block in soup.select(".dmNewParagraph")]
    records: list[dict[str, Any]] = []
    program = next((text for text in blocks if "PROGRAMA APOYO ACTIVO AL EMPLEO" in text.upper()), None)
    if program:
        date_match = re.search(r"\b(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+de\s+(\d{4})\b", program, re.I)
        order_year = re.search(r"\bOrden\s+\d+/((?:19|20)\d{2}),\s*de\s+(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\b", program, re.I)
        months = {name: index for index, name in enumerate(("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre").split(), 1)}
        document_date = None
        if date_match:
            try:
                document_date = date(int(date_match.group(3)), months[date_match.group(2).casefold()], int(date_match.group(1))).isoformat()
            except ValueError:
                pass
        elif order_year:
            try:
                document_date = date(int(order_year.group(1)), months[order_year.group(3).casefold()], int(order_year.group(2))).isoformat()
            except ValueError:
                pass
        records.append({
            "id": _stable_id("abenojar-empleo", page_url + "|" + program),
            "fuente": "web_municipal_empleo", "sede": "www.abenojar.es",
            "url": page_url, "fuente_url": page_url, "titulo": program,
            "categoria": "Ofertas de empleo", "fecha_documento": document_date,
            "descripcion": program, "adjuntos": [],
        })

    process = next((text for text in blocks if "PROCESO SELECTIVO EDUCADOR/A SOCIAL" in text.upper()), None)
    if process:
        attachments = []
        for anchor in soup.select("a[href]"):
            target = urljoin(page_url, anchor["href"])
            label = " ".join(anchor.get_text(" ", strip=True).split())
            if "/files/uploaded/" in target and label:
                attachments.append({"titulo": label, "url": target})
        records.append({
            "id": _stable_id("abenojar-empleo", page_url + "|" + process),
            "fuente": "web_municipal_empleo", "sede": "www.abenojar.es",
            "url": page_url, "fuente_url": page_url, "titulo": process,
            "categoria": "Ofertas de empleo", "descripcion": process,
            "adjuntos": attachments,
        })
    if not records:
        raise ValueError(f"La página oficial de ofertas de empleo no expone bloques reconocidos: {page_url}")
    return records


def parse_municipal_news_page(page: str, page_url: str = MUNICIPAL_NEWS_URL) -> list[dict[str, Any]]:
    """Read the municipality's separate public announcements page."""
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.get_text(" ", strip=True).split())
    title_match = re.search(r"ULTIMAS NOTICIAS COVID-19", text, re.I)
    if not title_match:
        raise ValueError(f"La página municipal de tablón no expone sus avisos: {page_url}")
    title = title_match.group(0)
    anchor = next((a for a in soup.select("a[href]") if "obtenga más detalles" in a.get_text(" ", strip=True).casefold()), None)
    attachments = []
    if anchor:
        attachments.append({"titulo": "Obtenga más detalles", "url": urljoin(page_url, anchor["href"])})
    return [{
        "id": _stable_id("abenojar-tablon-web", page_url + "|" + title),
        "fuente": "web_municipal_tablon", "sede": "www.abenojar.es",
        "url": attachments[0]["url"] if attachments else page_url,
        "fuente_url": page_url, "titulo": title, "categoria": "Tablón de anuncios",
        "descripcion": title, "adjuntos": attachments,
    }]


def enrich_municipal_news(record: dict[str, Any], page: str, page_url: str) -> dict[str, Any]:
    """Follow the exposed notice page and retain its exact heading/document."""
    soup = BeautifulSoup(page, "html.parser")
    title = next((" ".join(block.get_text(" ", strip=True).split()) for block in soup.select(".dmNewParagraph")
                  if "MEDIDAS ESPECIALES SALUD PÚBLICA COVID-19" in block.get_text(" ", strip=True).upper()), None)
    if not title:
        raise ValueError(f"El aviso enlazado desde el tablón no contiene un título reconocible: {page_url}")
    links = []
    for anchor in soup.select("a[href]"):
        target = urljoin(page_url, anchor["href"])
        if "/files/uploaded/" in target:
            links.append({"titulo": " ".join(anchor.get_text(" ", strip=True).split()) or title, "url": target})
    return {**record, "id": _stable_id("abenojar-tablon-web", record["fuente_url"] + "|" + title),
            "titulo": title, "url": page_url, "descripcion": title, "adjuntos": links}


def parse_ordinances_page(page: str, page_url: str = ORDINANCES_URL) -> list[dict[str, Any]]:
    """Capture the official fiscal and non-fiscal ordinance archive."""
    soup = BeautifulSoup(page, "html.parser")
    section = ""
    records: list[dict[str, Any]] = []
    for element in soup.find_all(["h2", "h3", "div"]):
        if element.name in {"h2", "h3"}:
            heading = element.get_text(" ", strip=True)
            if heading.upper() in {"ORDENANZAS FISCALES", "ORDENANZAS NO FISCALES"}:
                section = heading
        if element.name != "div" or "dmRespCol" not in (element.get("class") or []):
            continue
        title_heading = element.find("h3")
        pdf = element.select_one('a[href*="/files/uploaded/"]')
        if not title_heading or not pdf:
            continue
        # The site lays each ordinance card in order after the section heading.
        if not section:
            previous = title_heading.find_previous("h2")
            section = previous.get_text(" ", strip=True) if previous else ""
        short_title = " ".join(title_heading.get_text(" ", strip=True).split())
        designation = next((" ".join(h.get_text(" ", strip=True).split()) for h in element.find_all("h4")
                            if "ordenanza" in h.get_text(" ", strip=True).casefold()), None)
        title = f"{short_title} — {designation}" if designation else short_title
        number = re.search(r"\bnum\.?\s*(\d+)", designation or "", re.I)
        category = "ORDENANZAS FISCALES" if number else "ORDENANZAS NO FISCALES"
        target = urljoin(page_url, pdf["href"])
        canonical_target = target.split("?", 1)[0]
        records.append({
            "id": _stable_id("abenojar-ordenanza", canonical_target),
            "fuente": "web_municipal_ordenanzas", "sede": "www.abenojar.es",
            "url": target, "fuente_url": page_url, "titulo": title,
            "categoria": category, "descripcion": title,
            "adjuntos": [{"titulo": title, "url": target}],
        })
    if not records:
        raise ValueError(f"El archivo oficial de ordenanzas no expone documentos: {page_url}")
    return records


def _pager_state(page: str) -> tuple[int, bool]:
    soup = BeautifulSoup(page, "html.parser")
    pager = soup.find(id="j_id20:scroll_table")
    if not pager:
        return 1, False
    cells = pager.select("td")
    current = 1
    next_enabled = False
    for cell in cells:
        text = cell.get_text(" ", strip=True)
        classes = cell.get("class") or []
        if text.isdigit() and ("rich-datascr-act" in classes or "rich-datascr-button-act" in classes):
            current = int(text)
        if text == "»" and "rich-datascr-button-dsbld" not in classes:
            next_enabled = True
    return current, next_enabled


class AbenojarAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the complete dedicated municipal board, including its archive."""

    MAX_PAGES = MAX_PAGES

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = {"User-Agent": "homes-municipio-abenojar/1.0"}
        response = session.get(board_url, headers=headers, timeout=40)
        response.raise_for_status()
        if "tablón" not in response.text.casefold() and "tablon" not in response.text.casefold():
            raise ValueError(f"La respuesta no parece el eTablón oficial: {response.url}")
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        page_count = 0
        extra_pages_visited = 0

        def capture_pages(page: str, archive: bool) -> None:
            nonlocal truncated, page_count
            def fetch_next(current_page: str, target_page: int) -> str:
                view_state = _view_state(current_page)
                if not view_state:
                    raise ValueError("Missing JSF view state")
                form = BeautifulSoup(current_page, "html.parser").find("form", id="j_id20")
                if form is None:
                    raise ValueError("Missing JSF form")
                action = urljoin(response.url, form.get("action", ""))
                next_response = session.post(
                    action,
                    data={"j_id20:scroll": str(target_page), "ajaxSingle": "j_id20:scroll", "javax.faces.ViewState": view_state},
                    headers={**headers, "Faces-Request": "partial/ajax", "AJAXREQUEST": "j_id20", "Referer": response.url},
                    timeout=40,
                )
                next_response.raise_for_status()
                return _ajax_page(next_response.text)

            stream_rows, stream_truncated, visits = collect_pages(page, fetch_next, response.url, max_pages=self.MAX_PAGES)
            page_count += visits
            truncated = truncated or stream_truncated
            for item in stream_rows:
                records.setdefault(item["id"], item)

        capture_pages(response.text, archive=False)

        # The separate archive is an official exposed list and must be included.
        soup = BeautifulSoup(response.text, "html.parser")
        history = soup.select_one(".enlace_historico")
        form = soup.find("form", id="j_id20")
        if not history or not form:
            truncated = True
        else:
            history_event = re.search(r"\{\s*'([^']+)':", history.get("onclick", ""))
            view_state = _view_state(response.text)
            if not history_event or not view_state:
                truncated = True
            else:
                fields = {i.get("name"): i.get("value", "") for i in form.select("input[name]") if i.get("type") != "submit"}
                fields.update({select.get("name"): "" for select in form.select("select[name]")})
                fields[history_event.group(1)] = history_event.group(1)
                try:
                    archive_response = session.post(
                        urljoin(response.url, form.get("action", "")), data=fields,
                        headers={**headers, "Referer": response.url}, timeout=40,
                    )
                    archive_response.raise_for_status()
                    archive_page = archive_response.text
                    archive_label = BeautifulSoup(archive_page, "html.parser").get_text(" ", strip=True).casefold()
                    if "volver al tablón" not in archive_label and "volver al tablon" not in archive_label:
                        truncated = True
                    else:
                        capture_pages(archive_page, archive=True)
                except requests.RequestException:
                    truncated = True
        # Abenójar also exposes a separate employment list and a municipal
        # announcements page on its own website. They are dedicated lists, not
        # unrelated procurement or provincial-gazette feeds.
        for source_url, parser in (
            (EMPLOYMENT_URL, parse_employment_page),
            (MUNICIPAL_NEWS_URL, parse_municipal_news_page),
            (ORDINANCES_URL, parse_ordinances_page),
        ):
            try:
                source_response = session.get(source_url, headers=headers, timeout=40)
                source_response.raise_for_status()
                extra_pages_visited += 1
                if "abenojar.es" not in source_response.url:
                    raise ValueError(f"Redirección fuera del dominio municipal: {source_response.url}")
                items = parser(source_response.text, source_response.url)
                if source_url == MUNICIPAL_NEWS_URL:
                    for item in items:
                        detail_url = item["url"]
                        if detail_url != source_response.url:
                            detail_response = session.get(detail_url, headers=headers, timeout=40)
                            detail_response.raise_for_status()
                            extra_pages_visited += 1
                            item = enrich_municipal_news(item, detail_response.text, detail_response.url)
                        records.setdefault(item["id"], item)
                else:
                    for item in items:
                        records.setdefault(item["id"], item)
            except (requests.RequestException, ValueError):
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, page_count - 1) + extra_pages_visited, truncated=truncated)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
