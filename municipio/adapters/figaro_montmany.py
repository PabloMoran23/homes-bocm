"""Figaró-Montmany e-Tauler mirror and municipal planning inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

MUNICIPAL_HOME = "https://www.figaro-montmany.cat/"
ANNOUNCEMENTS_PAGE = "https://www.figaro-montmany.cat/ajuntament/informacio-oficial/tauler-danuncis?lang=ca"
URBANISM_PAGE = "https://www.figaro-montmany.cat/tema-a-tema/235-urbanisme"
ETAULER_BOARD = "https://tauler.seu.cat/inici.do?idens=813470005"
ETAULER_MIRROR = "https://tauler.seu-e.cat/inici?idEns=813470005"
ETAULER_WIDGET_ID = "13"
INE = "08134"


def _clean(value: str) -> str:
    return " ".join(value.split())


def _date(value: str | None) -> str | None:
    if not value:
        return None
    match = re.search(r"(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](\d{4})(?!\d)", value)
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


_MONTHS = {
    "gener": 1, "enero": 1, "febrer": 2, "febrero": 2,
    "març": 3, "marzo": 3, "abril": 4, "maig": 5, "mayo": 5,
    "juny": 6, "junio": 6, "juliol": 7, "julio": 7,
    "agost": 8, "agosto": 8, "setembre": 9, "septiembre": 9,
    "octubre": 10, "novembre": 11, "noviembre": 11,
    "desembre": 12, "diciembre": 12,
}


def _reference_date(value: str) -> str | None:
    match = re.search(r"(?<!\d)(\d{1,2})\s+(?:de\s+|d['’])\s*([a-zà-ÿ]+)\s+(?:de|del)\s+(\d{4})", value, re.I)
    if not match:
        return None
    month = _MONTHS.get(match[2].lower())
    if not month:
        return None
    try:
        return date(int(match[3]), month, int(match[1])).isoformat()
    except ValueError:
        return None


def parse_notice_list(markup: str, *, base_url: str = ETAULER_MIRROR) -> list[dict[str, Any]]:
    """Parse all notice rows in an e-Tauler list or the municipal RSS widget."""
    soup = BeautifulSoup(markup, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select('a[href*="idEdicte="]'):
        href = urljoin(base_url, anchor.get("href", ""))
        query = parse_qs(urlparse(href).query)
        if query.get("idEns", [None])[0] != "813470005":
            continue
        notice_id = query.get("idEdicte", [None])[0]
        title_node = anchor.select_one(".subtitle")
        title = _clean(title_node.get_text(" ", strip=True) if title_node else anchor.get_text(" ", strip=True))
        if not notice_id or not title:
            continue
        item = anchor.find_parent(class_="article-item") or anchor.parent
        description_node = item.select_one(".entradeta") if item else None
        date_node = item.select_one("time, .date, .fecha") if item else None
        date_value = (date_node.get("datetime") or date_node.get_text(" ", strip=True)) if date_node else None
        detail_url = f"https://tauler.seu-e.cat/detall?idEns=813470005&idEdicte={notice_id}"
        record: dict[str, Any] = {
            "id": f"etauler-813470005-{notice_id}",
            "fuente": "aoc_etauler",
            "sede": "tauler.seu-e.cat",
            "documento_id": notice_id,
            "url": detail_url,
            "url_tablero": ETAULER_MIRROR,
            "titulo": title,
        }
        if description_node:
            record["descripcion"] = _clean(description_node.get_text(" ", strip=True))
        reference_date = _reference_date(" ".join((title, record.get("descripcion", ""))))
        if reference_date:
            record["fecha_referencia"] = reference_date
        published = _date(date_value)
        if published:
            record["fecha_publicacion"] = published
        rows.setdefault(record["id"], record)
    return list(rows.values())


def _next_widget_page(markup: str, current_page: int) -> int | None:
    soup = BeautifulSoup(markup, "html.parser")
    for anchor in soup.select('a[rel="next"], a.next[href], a.pagination-next[href], [data-next-page]'):
        raw = anchor.get("data-next-page") or anchor.get("href", "")
        if raw.isdigit():
            target = int(raw)
        else:
            query = parse_qs(urlparse(raw).query)
            values = query.get("idpage") or query.get("page") or []
            if not values or not values[0].isdigit():
                continue
            target = int(values[0])
        if target > current_page:
            return target
    return None


def read_widget_pages(
    fetch: Callable[[int], str],
    *,
    max_pages: int = 100,
) -> tuple[list[dict[str, Any]], int, bool]:
    """Read an explicitly paginated widget; return rows, pages visited, truncation."""
    records: dict[str, dict[str, Any]] = {}
    seen_pages: set[int] = set()
    page = 0
    pages = 0
    truncated = False
    while True:
        if page in seen_pages or pages >= max_pages:
            truncated = True
            break
        seen_pages.add(page)
        markup = fetch(page)
        pages += 1
        rows = parse_notice_list(markup, base_url=MUNICIPAL_HOME)
        for row in rows:
            records.setdefault(row["id"], row)
        next_page = _next_widget_page(markup, page)
        if next_page is None:
            break
        if not rows or next_page in seen_pages:
            truncated = True
            break
        page = next_page
    return list(records.values()), pages, truncated


def parse_projects(markup: str) -> list[dict[str, Any]]:
    """Extract the published planning documents and RPUC link from the town page."""
    soup = BeautifulSoup(markup, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in soup.select("#page-documents a[href]"):
        target = urljoin(URBANISM_PAGE, anchor.get("href", ""))
        parsed = urlparse(target)
        if parsed.hostname != "www.figaro-montmany.cat" or not parsed.path.lower().endswith(".pdf"):
            continue
        title = _clean(anchor.get_text(" ", strip=True))
        if not title:
            continue
        key = "figaro-montmany-plan-" + hashlib.sha256(target.encode()).hexdigest()[:16]
        row: dict[str, Any] = {
            "id": key,
            "municipio": "Figaró-Montmany",
            "codigo_ine": INE,
            "titulo": title,
            "tipo": "modificacion_planeamiento_urbanistico",
            "url": URBANISM_PAGE,
            "url_documento": target,
            "source": "ayuntamiento",
            "origen": "inventario_urbanismo_municipal",
            "publication_ready": False,
            "geometry_status": "No se publica geometría vinculada al documento",
        }
        document_date = _date(title)
        if document_date:
            row["fecha_documento"] = document_date
        if "PMU-3" in title:
            page_text = soup.get_text(" ", strip=True)
            approval = re.search(r"\bEl ple de\s+(.{1,80}?)\s+va aprovar inicialment.{0,300}?\bPMU-3", page_text, re.I)
            approval_date = _reference_date(approval.group(1)) if approval else None
            if approval_date:
                row["fecha_aprob"] = approval_date
        rows[key] = row

    rpuc = soup.select_one('#page-links a[href*="rpucportal"]')
    if rpuc:
        target = rpuc.get("href", "")
        match = re.search(r"detallExpedient/(\d+)", target)
        if match:
            key = "figaro-montmany-rpuc-" + match.group(1)
            rows[key] = {
                "id": key,
                "municipio": "Figaró-Montmany",
                "codigo_ine": INE,
                "titulo": "Pla d'Ordenació Urbanística Municipal de Figaró-Montmany",
                "tipo": "POUM",
                "url": URBANISM_PAGE,
                "url_documento": target,
                "source": "ayuntamiento",
                "origen": "inventario_urbanismo_municipal",
                "rpuc_id": match.group(1),
                "publication_ready": False,
                "geometry_status": "No se publica geometría vinculada al registro",
            }
    if not rows:
        raise ValueError("El inventario municipal ya no expone documentos de planeamiento verificables")
    return list(rows.values())


class FigaroMontmanyAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or MUNICIPAL_HOME)

    @staticmethod
    def _request(session: requests.Session, method: str, url: str, data: dict[str, str] | None = None) -> str:
        response = session.request(method, url, data=data, timeout=30, headers={"User-Agent": "homes-municipio-figaro-montmany/1.0"})
        response.raise_for_status()
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        board_error = False
        try:
            board_markup = self._request(session, "GET", board_url)
            board_rows = parse_notice_list(board_markup, base_url=board_url)
            if board_rows:
                return BoardResult(board_url=board_url, anuncios=board_rows, clicks=0, truncated=False)
            # The current AOC redirect serves a React shell with no list records.
            board_error = True
        except requests.RequestException:
            board_error = True

        home_markup = self._request(session, "GET", MUNICIPAL_HOME)
        home = BeautifulSoup(home_markup, "html.parser")
        widget = home.select_one(".WidgetExternalRss[data-id]")
        if not widget or not widget.select_one(".o-widget__title") or "tauler" not in widget.select_one(".o-widget__title").get_text(" ", strip=True).lower():
            raise RuntimeError("No es troba el widget e-Tauler municipal")
        widget_id = widget.get("data-id") or ETAULER_WIDGET_ID

        def fetch_page(page: int) -> str:
            return self._request(session, "POST", urljoin(MUNICIPAL_HOME, "widget"), {"id": widget_id, "idpage": str(page)})

        notices, pages, widget_truncated = read_widget_pages(fetch_page)
        if not notices:
            raise RuntimeError(f"El tablón e-Tauler no expone anuncios en el widget municipal; URL de referencia: {ETAULER_BOARD}")
        return BoardResult(
            board_url=board_url,
            anuncios=notices,
            clicks=max(0, pages - 1),
            truncated=board_error or widget_truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(URBANISM_PAGE, timeout=30, headers={"User-Agent": "homes-municipio-figaro-montmany/1.0"})
        response.raise_for_status()
        return {**self._write(out_jsonl, parse_projects(response.text)), "source": URBANISM_PAGE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No se ha verificado un registro público fiable de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
