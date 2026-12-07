"""Public notice-board and public-exposure inventory for Sant Pere de Vilamajor.

The eAdministració notice board uses Wicket pagination on ``/board``. The
municipal ``Anuncis / Edictes`` page additionally lists public-exposure pages.
Both are official municipal sources and are returned as a deduplicated union.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://vilamajor.eadministracio.cat/board/"
PROJECTS_URL = "https://www.vilamajor.cat/ajuntament/anuncis-edictes"
USER_AGENT = "homes-municipio-sant-pere-de-vilamajor/1.0"
MAX_CLICKS = 60
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_WICKET = re.compile(r"wicketAjaxGet\(\s*['\"]([^'\"]+)['\"]", re.I | re.S)


def _iso_day(value: str | None) -> str | None:
    match = _DMY.fullmatch((value or "").strip())
    if not match:
        return None
    try:
        day, month, year = (int(part) for part in match.groups())
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def _canonical(url: str) -> str:
    parsed = urlparse(url)
    return parsed._replace(query="", fragment="").geturl().rstrip("/")


def _id(prefix: str, identity: str) -> str:
    return f"spv-{prefix}-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]


def parse_board_page(page: str, board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Parse one HTML page (or Wicket component HTML) without category filters."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for tr in soup.select("tr"):
        cells = {td.get("class", [""])[0]: td.get_text(" ", strip=True)
                 for td in tr.select(":scope > td[class]") if td.get("class")}
        title_cell = tr.select_one("td.class_name")
        title_link = title_cell.select_one("a[href]") if title_cell else None
        title = title_link.get("title", "").strip() if title_link else ""
        if not title and title_link:
            title = title_link.get_text(" ", strip=True)
        if not title:
            continue
        notice_url = urljoin(board_url, html.unescape(title_link.get("href", "")))
        if not notice_url.startswith(("https://", "http://")):
            continue
        parsed_url = urlparse(notice_url)
        if parsed_url.hostname != "vilamajor.eadministracio.cat":
            continue
        match = re.search(r"/preview-document/([0-9a-f-]{36})(?:/|$)", parsed_url.path, re.I)
        doc_id = match.group(1).lower() if match else _canonical(notice_url)
        row: dict[str, Any] = {
            "id": _id("board", doc_id),
            "fuente_original": "tauler_eadministracio",
            "source_url": _canonical(board_url),
            "documento_id": doc_id,
            "url": _canonical(notice_url),
            "titulo": title,
        }
        fields = {
            "class_folderCode": "expediente",
            "class_folderName": "procedimiento",
            "class_boardCategory": "categoria",
            "class_description": "descripcion",
        }
        for css, key in fields.items():
            if cells.get(css):
                row[key] = cells[css]
        publication = _iso_day(cells.get("class_dateFrom"))
        finish = _iso_day(cells.get("class_dateTo") or cells.get("class_endDate"))
        if publication:
            row["fecha_publicacion"] = publication
        if finish:
            row["fecha_fin"] = finish
        # The preview page is the official document target. The reader does not
        # guess direct PDF download URLs from Wicket's short-lived tokens.
        rows.append(row)
    return rows


def parse_exposure_index(page: str, page_url: str = PROJECTS_URL) -> list[dict[str, Any]]:
    """Read the municipality's explicit ``Projectes i memòries`` list."""
    soup = BeautifulSoup(page, "html.parser")
    subtitle = soup.find(lambda tag: tag.name == "div" and "subtitle" in tag.get("class", [])
                         and "Projectes i memòries" in tag.get_text(" ", strip=True))
    if subtitle is None:
        raise ValueError("Municipal public-exposure list was not found")
    widget = subtitle.find_parent("div", class_="dinamic")
    # On the current municipal CMS the list is the next widget after the label.
    list_widget = widget.find_next("ul", class_="widgetMenu") if widget else None
    if list_widget is None:
        raise ValueError("Municipal public-exposure list markup changed")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in list_widget.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        target = _canonical(urljoin(page_url, anchor["href"]))
        parsed = urlparse(target)
        if parsed.hostname != "www.vilamajor.cat" or not parsed.path.startswith("/ajuntament/anuncis-edictes/"):
            continue
        if not title:
            continue
        key = _id("exposure", target)
        rows[key] = {
            "id": key,
            "fuente_original": "anuncis_edictes_municipal",
            "source_url": _canonical(page_url),
            "titulo": title,
            "url": target,
        }
    if not rows:
        raise ValueError("Municipal public-exposure list contained no entries")
    return list(rows.values())


def _more_request(page: str) -> str | None:
    soup = BeautifulSoup(page, "html.parser")
    container = soup.select_one(".more_results")
    if not container:
        return None
    button = container.select_one("button[onclick]")
    if not button:
        return None
    match = _WICKET.search(button.get("onclick", ""))
    return match.group(1) if match else None


def _ajax_rows(response: str) -> tuple[list[dict[str, Any]], str | None]:
    """Extract Wicket's added row components and the next ``show more`` link."""
    try:
        root = ET.fromstring(response)
    except ET.ParseError as exc:
        raise ValueError("Malformed Wicket pagination response") from exc
    if root.tag != "ajax-response":
        raise ValueError("Unexpected Wicket pagination response")
    rendered = []
    for component in root.findall("component"):
        fragment = component.text or ""
        if "<tr" in fragment or "more_results" in fragment:
            rendered.append(fragment)
    markup = "\n".join(rendered)
    return parse_board_page(markup), _more_request(markup)


def _extract_attachments(page: str, page_url: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(page, "html.parser")
    found: dict[str, dict[str, str]] = {}
    for element in soup.select("iframe[src], embed[src], object[data], a[href]"):
        href = element.get("src") or element.get("data") or element.get("href") or ""
        target = _canonical(urljoin(page_url, html.unescape(href)))
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname not in {
            "vilamajor.eadministracio.cat", "www.vilamajor.cat", "media.vilamajor.cat"
        }:
            continue
        path = parsed.path.lower()
        if not (path.endswith((".pdf", ".doc", ".docx", ".xls", ".xlsx", ".odt", ".zip"))
                or "/preview/pdf/" in path):
            continue
        label = element.get("title") or element.get_text(" ", strip=True) or "Document adjunt"
        found[target] = {"titulo": label, "url": target}
    return list(found.values())


class SantPereDeVilamajorAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.vilamajor.cat")

    def _fetch(self, session: requests.Session, url: str, *, ajax: bool = False) -> str:
        headers = {"User-Agent": self.config.get("user_agent", USER_AGENT)}
        if ajax:
            headers.update({"Wicket-Ajax": "true", "Wicket-Ajax-BaseURL": "board",
                            "Accept": "text/xml", "X-Requested-With": "XMLHttpRequest"})
        response = session.get(url, headers=headers, timeout=35)
        response.raise_for_status()
        if response.url.split("?", 1)[0].rstrip("/") not in {
            "https://vilamajor.eadministracio.cat/board",
            "https://www.vilamajor.cat/ajuntament/anuncis-edictes",
        } and urlparse(response.url).hostname not in {"vilamajor.eadministracio.cat", "www.vilamajor.cat"}:
            raise ValueError(f"Unexpected source redirect: {response.url}")
        return response.text

    def _read_board(self, board_url: str, fetch: Callable[[str, bool], str] | None = None,
                    max_clicks: int = MAX_CLICKS) -> BoardResult:
        get = fetch or (lambda url, ajax: self._fetch(self._session, url, ajax=ajax))
        first = get(board_url, False)
        rows = parse_board_page(first, board_url)
        if not rows:
            raise ValueError("Official eAdministració board returned no parseable notices")
        by_id = {row["id"]: row for row in rows}
        more = _more_request(first)
        clicks = 0
        seen_pages: set[frozenset[str]] = set()
        truncated = False
        while more and clicks < max_clicks:
            request_url = urljoin(board_url, html.unescape(more))
            try:
                response = get(request_url, True)
                page_rows, next_more = _ajax_rows(response)
            except Exception:  # noqa: BLE001 - keep captured rows and flag gap
                truncated = True
                break
            clicks += 1
            signature = frozenset(row["id"] for row in page_rows)
            if signature and signature in seen_pages:
                truncated = True
                break
            if signature:
                seen_pages.add(signature)
            new_count = 0
            for row in page_rows:
                if row["id"] not in by_id:
                    by_id[row["id"]] = row
                    new_count += 1
            if not page_rows:
                # Empty responses do not prove the end when the source offered
                # another page; preserve earlier rows and report a gap.
                truncated = True
                break
            if next_more and new_count == 0:
                truncated = True
                break
            more = next_more
        if more and clicks >= max_clicks:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks,
                           truncated=truncated)

    def read_anuncios(self, board_url: str) -> BoardResult:
        board_url = _canonical(board_url)
        if board_url not in {_canonical(BOARD_URL), "https://vilamajor.eadministracio.cat"}:
            raise ValueError(f"Unexpected official board URL: {board_url}")
        self._session = requests.Session()
        try:
            result = self._read_board(BOARD_URL)
            # The municipal static index is a separate official public-exposure
            # feed; preserve its entries in the union, even without dates.
            try:
                exposure_html = self._fetch(self._session, PROJECTS_URL)
                exposure = parse_exposure_index(exposure_html)
            except Exception:  # noqa: BLE001 - report partial source coverage
                result.truncated = True
                exposure = []
            combined = {row["id"]: row for row in result.anuncios}
            for row in exposure:
                combined.setdefault(row["id"], row)
            result.anuncios = list(combined.values())
            # Board previews embed a public PDF and municipal exposure pages
            # link their files directly. Save those URLs with each notice.
            def attachment_page(row: dict[str, Any]) -> tuple[str, list[dict[str, str]]]:
                response = requests.get(row["url"], timeout=35, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                if urlparse(response.url).hostname not in {"vilamajor.eadministracio.cat", "www.vilamajor.cat"}:
                    raise ValueError(f"Unexpected document redirect: {response.url}")
                return row["id"], _extract_attachments(response.text, response.url)

            attachment_gaps = False
            with ThreadPoolExecutor(max_workers=8) as pool:
                futures = [pool.submit(attachment_page, row) for row in result.anuncios]
                for future in as_completed(futures):
                    try:
                        notice_id, attachments = future.result()
                        if attachments:
                            next(row for row in result.anuncios if row["id"] == notice_id)["adjuntos"] = attachments
                    except Exception:  # noqa: BLE001 - mark a document detail-page gap
                        attachment_gaps = True
            result.truncated = result.truncated or attachment_gaps
            return result
        finally:
            self._session.close()

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "publication_ready": False}

    def _read_exposure_projects(self) -> list[dict[str, Any]]:
        response = requests.get(PROJECTS_URL, timeout=35, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = []
        for notice in parse_exposure_index(response.text):
            detail = requests.get(notice["url"], timeout=35, headers={"User-Agent": USER_AGENT})
            detail.raise_for_status()
            rows.append({
                "id": _id("project", notice["url"]),
                "municipio": "Sant Pere de Vilamajor",
                "codigo_ine": "08234",
                "titulo": notice["titulo"],
                "tipo": "projecte o memòria en exposició pública",
                "url": notice["url"],
                "inventory_url": PROJECTS_URL,
                "source": "ayuntamiento",
                "origen": "projectes_i_memories_en_exposicio_publica",
                "fecha": None,
                "fecha_publicacion": None,
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "No se publica geometría verificable en el inventario municipal",
                "documentos": _extract_attachments(detail.text, detail.url),
            })
        return rows

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_jsonl(out_jsonl, self._read_exposure_projects())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_jsonl(out_jsonl, []) | {"status": "disabled", "reason": "No public register of granted licences was verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
