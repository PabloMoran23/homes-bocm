"""Carrión de Calatrava official board and planning-document inventory."""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=009"
MIRROR_BASE = "https://sedescr.dipucr.es/contenido/general/etablon/repositorio/009/"
BOARD_HOST = "etablon.dipucr.es"
PLANNING_URL = "https://www.carriondecalatrava.es/areas-y-servicios/urbanismo/plan-de-ordenacion-municipal"
USER_AGENT = "homes-municipio-carrion-de-calatrava/1.0"
MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
          "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}
_FILE = re.compile(r"'nombreArchivo'\s*:\s*'([^']+\.(?:pdf|docx?|xlsx?|odt|zip))'", re.I)


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    try:
        day, mon, year = value.strip().split()[:3]
        return datetime(int(year), MONTHS[mon[:3]], int(day)).date().isoformat()
    except (ValueError, KeyError):
        return None


def _form_data(soup: BeautifulSoup) -> dict[str, str]:
    form = soup.find("form")
    if not form:
        raise ValueError("El tablón no contiene un formulario JSF")
    data: dict[str, str] = {}
    for element in form.select("input[name], select[name], textarea[name]"):
        name = element.get("name")
        if not name or element.get("type") in {"submit", "button", "checkbox", "radio", "image"}:
            continue
        if element.name == "select":
            selected = element.select_one("option[selected]") or element.select_one("option")
            data[name] = selected.get("value", "") if selected else ""
        else:
            data[name] = element.get("value", "") or ""
    return data


def parse_board_page(page: str, board_url: str = BOARD_URL) -> list[dict]:
    """Parse one visible board page, retaining every category and source field."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table#j_id20\\:tabla_publicaciones") or soup.select_one("table.rich-table")
    if table is None:
        raise ValueError("No se encontró la tabla oficial de publicaciones")
    records: list[dict] = []
    for tr in table.select("tr"):
        cells = tr.select("td")
        title_link = tr.select_one("a.publicacion")
        if not title_link or len(cells) < 5:
            continue
        title = title_link.get_text(" ", strip=True)
        onclick = title_link.get("onclick", "")
        file_match = _FILE.search(onclick)
        if not title or not file_match:
            continue
        filename = file_match.group(1)
        description = cells[1].get_text(" ", strip=True)
        origin = cells[2].get_text(" ", strip=True)
        category = cells[3].get_text(" ", strip=True)
        vigencia = cells[4]
        start_node = vigencia.select_one(".fecha-inicio")
        end_node = vigencia.select_one(".fecha-fin")
        start = _iso(start_node.get_text(" ", strip=True) if start_node else None)
        end = _iso(end_node.get_text(" ", strip=True) if end_node else None)
        document_url = urljoin(MIRROR_BASE, filename)
        identity = f"{urlparse(board_url).netloc}|{filename}"
        records.append({
            "id": "dipucr-carrion-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "fuente": "tablon_dipucr",
            "sede": BOARD_HOST,
            "documento_id": re.sub(r"\.[^.]+$", "", filename),
            "url": document_url,
            "url_tablero": board_url,
            "titulo": title,
            "descripcion": description or None,
            "origen": origin or None,
            "categoria": category or None,
            "fecha_inicio_vigencia": start,
            "fecha_fin_vigencia": end,
            "adjuntos": [{"titulo": filename, "url": document_url}],
        })
    return records


def _actions(page: str) -> list[tuple[str, dict[str, str]]]:
    """Extract JSF category, history and rendered paginator actions."""
    soup = BeautifulSoup(page, "html.parser")
    result: list[tuple[str, dict[str, str]]] = []
    for link in soup.select("form a[onclick]"):
        onclick = link.get("onclick", "")
        params: dict[str, str] = {}
        # JSF's generated action objects contain a single control parameter and
        # sometimes a category value. Only accept controls in the board form.
        m = re.search(r"\{([^{}]+)\},\s*''\)", onclick)
        if not m:
            continue
        for key, value in re.findall(r"'([^']+)'\s*:\s*'([^']*)'", m.group(1)):
            params[key] = value
        if params:
            label = link.get_text(" ", strip=True)
            if label == "Ver Histórico" or label == "Últimas publicaciones" or params.get("codCategoria"):
                result.append((label, params))
    return result


def page_numbers(page: str) -> list[int]:
    """Return enabled numeric RichFaces paginator buttons in displayed order."""
    soup = BeautifulSoup(page, "html.parser")
    pager = soup.select_one("table#j_id20\\:scroll_table")
    if not pager:
        return []
    out = []
    for cell in pager.select("td"):
        if any("dsbld" in str(c) for c in cell.get("class", [])):
            continue
        value = cell.get_text(" ", strip=True)
        if value.isdigit():
            out.append(int(value))
    return out


def _page_target(page: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    pager = soup.select_one("table#j_id20\\:scroll_table")
    if not pager:
        return None
    cells = pager.select("td")
    active = next((int(cell.get_text(strip=True)) for cell in cells
                   if "rich-datascr-act" in cell.get("class", [])
                   and cell.get_text(strip=True).isdigit()), None)
    if active is None:
        return None
    numbers = page_numbers(page)
    if active + 1 in numbers:
        return str(active + 1)
    for cell in cells:
        classes = cell.get("class", [])
        if "rich-datascr-button" in classes and not any("dsbld" in c for c in classes):
            if "next" in cell.get("onclick", ""):
                return "next"
    return None


def _response_page(body: str) -> str:
    """Unwrap an A4J partial response and return the updated board table/page."""
    if "<ajax-response" not in body:
        return body
    try:
        root = ElementTree.fromstring(body)
        for component in root.findall("component"):
            if component.get("id", "").endswith("tabla_publicaciones") and component.text:
                return component.text
    except ElementTree.ParseError:
        pass
    return body


def _table_signature(page: str) -> tuple[str, ...]:
    page = _response_page(page)
    try:
        return tuple(x["id"] for x in parse_board_page(page))
    except ValueError:
        return ()


def parse_planning_inventory(page: str, url: str = PLANNING_URL) -> list[dict]:
    soup = BeautifulSoup(page, "html.parser")
    docs = []
    for anchor in soup.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        target = urljoin(url, anchor["href"])
        parsed = urlparse(target)
        if parsed.hostname not in {"www.carriondecalatrava.es", "carriondecalatrava.es"}:
            continue
        if "/wp-content/uploads/" not in parsed.path or not title:
            continue
        docs.append({"titulo": title, "url": target})
    deduped = {doc["url"]: doc for doc in docs}
    if not deduped:
        raise ValueError("El inventario municipal del POM no contiene documentos")
    return [{
        "id": "carrion-pom-" + hashlib.sha256(url.encode()).hexdigest()[:16],
        "municipio": "Carrión de Calatrava",
        "codigo_ine": "13031",
        "titulo": "Plan de Ordenación Municipal (POM)",
        "tipo": "inventario_documental_planeamiento",
        "url": url,
        "documentos": sorted(deduped.values(), key=lambda item: item["url"]),
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_municipal",
        "publication_ready": False,
        "geometry_status": "unavailable",
    }]


class CarrionDeCalatravaAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        found: dict[str, dict] = {}
        clicks = 0
        truncated = False

        def add_page(html: str) -> None:
            for record in parse_board_page(html, board_url):
                found.setdefault(record["id"], record)

        def open_session() -> tuple[requests.Session, requests.Response]:
            session = requests.Session()
            session.headers.update({"User-Agent": USER_AGENT})
            response = session.get(board_url, timeout=30)
            response.raise_for_status()
            if urlparse(response.url).hostname != BOARD_HOST:
                raise ValueError("Redirección fuera del tablón oficial de Diputación")
            if not BeautifulSoup(response.text, "html.parser").select_one("table#j_id20\\:tabla_publicaciones"):
                raise ValueError("La respuesta no contiene el tablón de publicaciones")
            return session, response

        def submit_action(session: requests.Session, response: requests.Response,
                          page: str, params: dict[str, str]) -> requests.Response:
            soup = BeautifulSoup(page, "html.parser")
            data = _form_data(soup)
            data.update(params)
            action = urljoin(response.url, soup.form.get("action") or response.url)
            result = session.post(action, data=data, timeout=30)
            result.raise_for_status()
            return result

        def collect_view(session: requests.Session, response: requests.Response,
                         page: str) -> None:
            nonlocal clicks, truncated
            add_page(page)
            seen_pages: set[tuple[str, ...]] = {_table_signature(page)}
            while True:
                target = _page_target(page)
                if target is None:
                    return
                if clicks >= 1000:
                    truncated = True
                    return
                time.sleep(0.05)
                try:
                    result = submit_action(session, response, page,
                                           {"j_id20:scroll": target, "ajaxSingle": "j_id20:scroll"})
                except requests.RequestException:
                    truncated = True
                    return
                clicks += 1
                next_page = _response_page(result.text)
                signature = _table_signature(next_page)
                if not signature or signature in seen_pages:
                    truncated = True
                    return
                seen_pages.add(signature)
                add_page(next_page)
                page = result.text
                response = result

        # Latest publications list, including any page controls it exposes.
        session, response = open_session()
        initial = response.text
        collect_view(session, response, initial)
        actions = _actions(initial)
        # The category links are separate official lists. Re-open a clean JSF
        # session for each so a previous category or archive selection cannot
        # leak into the next request.
        for label, params in actions:
            if label in {"Ver Histórico", "Últimas publicaciones"}:
                continue
            try:
                category_session, category_response = open_session()
                result = submit_action(category_session, category_response, category_response.text, params)
                clicks += 1
                collect_view(category_session, result, result.text)
            except requests.RequestException:
                truncated = True

        # Archive is a separate, municipality-wide list and is paginated.
        history_params = next((params for label, params in actions if label == "Ver Histórico"), None)
        if history_params is None:
            truncated = True
        else:
            try:
                history_session, history_response = open_session()
                result = submit_action(history_session, history_response, history_response.text, history_params)
                clicks += 1
                collect_view(history_session, result, result.text)
            except requests.RequestException:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(found.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = parse_planning_inventory(response.text, response.url)
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
