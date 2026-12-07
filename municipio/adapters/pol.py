"""Lectores oficiales de anuncios y planeamiento de Pol (Lugo)."""
from __future__ import annotations

import hashlib
import html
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

BOARD_HOST = "concellopol.sedelectronica.gal"
BOARD_URL = f"https://{BOARD_HOST}/board"
CATEGORY_URLS = (
    f"{BOARD_URL}/975040b6-f59b-11de-b600-00237da12c6a",  # Anuncios
    f"{BOARD_URL}/975b37c8-f59b-11de-b600-00237da12c6a",  # Axudas e subvencións
    f"{BOARD_URL}/974e6d5e-f59b-11de-b600-00237da12c6a",  # Bandos
    f"{BOARD_URL}/9753e838-f59b-11de-b600-00237da12c6a",  # Emprego público
    f"{BOARD_URL}/97521486-f59b-11de-b600-00237da12c6a",  # Ordenanzas
    f"{BOARD_URL}/9755bc62-f59b-11de-b600-00237da12c6a",  # Órganos de goberno
    f"{BOARD_URL}/97579028-f59b-11de-b600-00237da12c6a",  # Orzamento
    f"{BOARD_URL}/975963e4-f59b-11de-b600-00237da12c6a",  # Urbanismo
)
BOARD_LISTS = (BOARD_URL, *CATEGORY_URLS)
SIOTUGA_URBANISM = "https://siotuga.xunta.gal/siotuga/urb?lang=es_ES"
SIOTUGA_PLAN = "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/POL/documents/0687no001.pdf"
MAX_CLICKS_PER_LIST = 60
_AJAX = re.compile(r"wicketAjaxGet\(\s*['\"]([^'\"]+)['\"]", re.I)
_DATE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _iso(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    try:
        day, month, year = (int(part) for part in match.groups())
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _value(row: BeautifulSoup, name: str) -> str | None:
    cell = row.select_one(f".class_{name}")
    value = cell.get_text(" ", strip=True) if cell else ""
    return value or None


def parse_notice_rows(fragment: str, source_url: str) -> list[dict]:
    """Parse notice rows from either a full board page or Wicket components."""
    soup = BeautifulSoup(fragment, "html.parser")
    records: dict[str, dict] = {}
    for row in soup.select("tr"):
        title_cell = row.select_one(".class_name")
        title_link = title_cell.select_one('a[href*="preview-document/"]') if title_cell else None
        title = title_link.get_text(" ", strip=True) if title_link else ""
        if not title:
            continue
        notice_url = urljoin(source_url, title_link.get("href", "")) if title_link else source_url
        if urlparse(notice_url).hostname != BOARD_HOST:
            continue
        match = re.search(r"/preview-document/([0-9a-f-]{36})(?:$|[?#])", notice_url, re.I)
        document_id = match.group(1).lower() if match else None
        identity = document_id or "|".join((title, _value(row, "folderCode") or "", _value(row, "dateFrom") or ""))
        stable_id = "pol-tablon-" + hashlib.sha256(f"{BOARD_HOST}|{identity}".encode()).hexdigest()[:24]
        date = _iso(_value(row, "dateFrom"))
        record = {
            "id": stable_id,
            "fuente": "concellopol_sedelectronica",
            "sede": BOARD_HOST,
            "documento_id": document_id,
            "url": notice_url,
            "titulo": title,
            "expediente": _value(row, "folderCode"),
            "procedimiento": _value(row, "folderName"),
            "categoria": _value(row, "boardCategory"),
            "descripcion": _value(row, "description"),
            "fecha_publicacion": date,
            "adjuntos": [{"titulo": title, "url": notice_url}],
            "fuentes_listado": [source_url],
        }
        records.setdefault(stable_id, record)
    return list(records.values())


def _more_url(fragment: str, base_url: str) -> str | None:
    soup = BeautifulSoup(fragment, "html.parser")
    button = soup.select_one(".more_results button[onclick]")
    match = _AJAX.search(button.get("onclick", "")) if button else None
    return urljoin(base_url, html.unescape(match.group(1))) if match else None


def _read_list(session: requests.Session, list_url: str, max_clicks: int, delay_s: float):
    response = session.get(list_url, timeout=35)
    response.raise_for_status()
    if urlparse(response.url).hostname != BOARD_HOST:
        raise ValueError(f"Taboleiro redirixido fóra do dominio oficial: {response.url}")
    first = response.text
    soup = BeautifulSoup(first, "html.parser")
    table = soup.select_one("table.AdvertisementBoardListPanel")
    if not table:
        raise ValueError(f"Resposta non recoñecida como taboleiro municipal: {list_url}")
    empty_confirmed = "emptyTable" in (table.get("class") or [])
    rows = parse_notice_rows(first, list_url)
    next_url = _more_url(first, response.url)
    clicks = 0
    truncated = False
    seen_requests: set[str] = set()
    seen_ids = {row["id"] for row in rows}
    while next_url:
        if clicks >= max_clicks or next_url in seen_requests:
            truncated = True
            break
        seen_requests.add(next_url)
        if delay_s:
            time.sleep(delay_s)
        try:
            page = session.get(
                next_url,
                timeout=35,
                headers={
                    "Wicket-Ajax": "true",
                    "Wicket-Ajax-BaseURL": urlparse(response.url).path.lstrip("/") or "board",
                    "X-Requested-With": "XMLHttpRequest",
                    "Accept": "text/xml",
                    "Referer": response.url,
                },
            )
            page.raise_for_status()
        except requests.RequestException:
            truncated = True
            break
        clicks += 1
        if urlparse(page.url).hostname != BOARD_HOST:
            truncated = True
            break
        try:
            root = ElementTree.fromstring(page.text)
        except ElementTree.ParseError:
            truncated = True
            break
        if root.tag != "ajax-response":
            truncated = True
            break
        fragments = [node.text or "" for node in root.findall("component")]
        added = []
        for fragment in fragments:
            added.extend(parse_notice_rows(fragment, list_url))
        new_rows = [row for row in added if row["id"] not in seen_ids]
        for row in added:
            if row["id"] not in seen_ids:
                seen_ids.add(row["id"])
                rows.append(row)
        more_fragments = [fragment for fragment in fragments if "more_results" in fragment]
        next_page = next((_more_url(fragment, response.url) for fragment in more_fragments if _more_url(fragment, response.url)), None)
        # A nonempty AJAX response with no rows and no replacement pager did not
        # prove completion: mark a partial read rather than retire prior notices.
        if not new_rows and not next_page:
            truncated = True
            break
        next_url = next_page
    if not rows and not empty_confirmed:
        raise ValueError(f"Taboleiro sen avisos nin confirmación oficial de baleiro: {list_url}")
    return rows, clicks, truncated


class PolAyuntamientoAdapter(AyuntamientoAdapter):
    """Captura do taboleiro municipal completo e inventario SIOTUGA."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urlparse(board_url).hostname != BOARD_HOST or urlparse(board_url).path.rstrip("/") != "/board":
            raise ValueError(f"URL oficial do taboleiro non válida: {board_url}")
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-pol/1.0"})
        union: dict[str, dict] = {}
        clicks = 0
        truncated = False
        lists_visited = []
        list_stats = []
        delay_s = float(self.config.get("request_delay_s", 0.15))
        for list_url in BOARD_LISTS:
            lists_visited.append(list_url)
            try:
                rows, list_clicks, list_truncated = _read_list(session, list_url, MAX_CLICKS_PER_LIST, delay_s)
            except Exception:
                list_stats.append({"url": list_url, "status": "failed"})
                if list_url == board_url and not union:
                    raise
                truncated = True
                continue
            clicks += list_clicks
            truncated = truncated or list_truncated
            list_stats.append({"url": list_url, "status": "ok", "rows": len(rows), "ajax_pages": list_clicks, "truncated": list_truncated})
            for row in rows:
                current = union.get(row["id"])
                if current is None:
                    union[row["id"]] = row
                elif list_url not in current["fuentes_listado"]:
                    current["fuentes_listado"].append(list_url)
        if not union:
            raise ValueError(f"Taboleiro municipal accesible pero non confirmou avisos: {board_url}")
        self.last_anuncios_coverage = {"lists_visited": lists_visited, "list_stats": list_stats, "clicks": clicks}
        return BoardResult(board_url=board_url, anuncios=list(union.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(SIOTUGA_URBANISM, timeout=35, headers={"User-Agent": "homes-municipio-pol/1.0"})
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser", from_encoding="utf-8")
        municipal_row = next((row for row in soup.select("tr") if row.select_one("td") and row.select_one("td").get_text(strip=True) == "27046"), None)
        if municipal_row is None:
            raise ValueError("SIOTUGA non publicou o rexistro de Pol 27046")
        cells = municipal_row.find_all("td")
        if len(cells) < 5:
            raise ValueError("Fila de Pol incompleta en SIOTUGA")
        title = " — ".join(value for value in (cells[2].get_text(" ", strip=True), "Pol (Lugo)") if value)
        date = cells[3].get_text(" ", strip=True) or None
        if date and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            raise ValueError(f"Data de aprobación SIOTUGA inesperada: {date}")
        row = {
            "id": "pol-planeamiento-general-27046",
            "municipio": "Pol",
            "codigo_ine": "27046",
            "titulo": title,
            "tipo": "planeamiento_urbanistico_general",
            "fecha_aprob": date,
            "estado_planeamiento": cells[4].get_text(" ", strip=True),
            "url": SIOTUGA_PLAN,
            "inventory_url": SIOTUGA_URBANISM,
            "source": "xunta_siotuga",
            "origen": "inventario_planeamiento_general_siotuga",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        return {**self._write(Path(out_jsonl), [row]), "coverage": "planeamiento_general_siotuga"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        result = self._write(Path(out_jsonl), [])
        return {**result, "disabled": True, "reason": "Non se verificou un rexistro municipal público de licenzas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
