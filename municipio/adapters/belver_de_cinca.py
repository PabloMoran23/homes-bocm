"""Public Sedipualba notice board and retired-notice archive for Belver de Cinca."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://belverdecinca.sedipualba.es"
BOARD = BASE + "/tablondeanuncios/default.aspx"
ACTIVE_BOARD = BASE + "/tablondeanuncios/"
ARCHIVE_BOARD = BOARD + "?pub=false"
MUNICIPAL_WEB_BOARD = "https://www.belverdecinca.es/tabl%C3%B3n-de-anuncios"
RSS = BASE + "/tablondeanuncios/tablon_rss.aspx"
USER_AGENT = "homes-municipio-belver-de-cinca/1.0"
YEAR_FIELD = "ctl00$ctl00$cphM$cph$ddlAño"
PAGE_FIELD = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
_DMY = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")
_SPANISH_DATE = re.compile(r"(\d{1,2})\s+([a-záéíóú]+)\s+(\d{4})", re.I)
_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _iso(value: str | None) -> str | None:
    match = _DMY.fullmatch((value or "").strip())
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_listing(page: str, listing_url: str) -> list[dict[str, Any]]:
    """Parse one active/archive listing page; retain every notice row."""
    soup = BeautifulSoup(page, "html.parser")
    found = []
    for row in soup.select("table.gridview tr"):
        anchor = row.select_one('a[href*="anuncio.aspx?id="]')
        if not anchor:
            continue
        href = urljoin(listing_url, anchor.get("href", ""))
        parsed = urlparse(href)
        if parsed.hostname != urlparse(BASE).hostname:
            continue
        query = parse_qs(parsed.query)
        notice_id = (query.get("id") or [None])[0]
        if not notice_id or not notice_id.isdigit():
            continue
        cells = row.find_all("td", recursive=False)
        date_text = cells[1].get_text(" ", strip=True) if len(cells) > 1 else ""
        dates = [part.strip() for part in date_text.split("-")]
        title = cells[-1].get_text(" ", strip=True) if len(cells) > 2 else ""
        if not title:
            title = anchor.get("title", "").replace("Haga clic aquí para ver el anuncio", "").strip()
        if not title:
            continue
        found.append({
            "id": f"sedipualba-belver-de-cinca-{notice_id}",
            "fuente": "sedipualba",
            "sede": urlparse(BASE).hostname,
            "documento_id": notice_id,
            "url": href,
            "titulo": title,
            "fecha_publicacion": _iso(dates[0]) if dates else None,
            "fecha_fin": _iso(dates[1]) if len(dates) > 1 else None,
        })
    return found


def parse_municipal_web_listing(page: str, listing_url: str = MUNICIPAL_WEB_BOARD) -> list[dict[str, Any]]:
    """Parse the municipality's own legacy public notice archive."""
    soup = BeautifulSoup(page, "html.parser")
    records = []
    for card in soup.select(".portlet-asset-publisher .card-body"):
        anchor = card.select_one("a.card-title[href]")
        if not anchor:
            continue
        href = urljoin(listing_url, anchor["href"])
        parsed = urlparse(href)
        if parsed.hostname != "www.belverdecinca.es" or "/asset_publisher/" not in parsed.path:
            continue
        asset_id = re.search(r"/id/(\d+)", parsed.path)
        if not asset_id:
            continue
        title = anchor.get_text(" ", strip=True)
        record: dict[str, Any] = {
            "id": f"belver-web-board-{asset_id.group(1)}",
            "fuente": "web_municipal",
            "documento_id": asset_id.group(1),
            "url": href,
            "titulo": title,
        }
        date_node = card.select_one(".date")
        date_match = _SPANISH_DATE.search(date_node.get_text(" ", strip=True).lower()) if date_node else None
        if date_match:
            day, month, year = date_match.groups()
            try:
                record["fecha_publicacion"] = datetime(int(year), _MONTHS[month], int(day)).date().isoformat()
            except (ValueError, KeyError):
                record["fecha_publicacion"] = None
        category = card.select_one(".category")
        if category and category.get_text(" ", strip=True):
            record["categoria"] = category.get_text(" ", strip=True)
        description = card.select_one(".card-text")
        if description and description.get_text(" ", strip=True):
            record["descripcion"] = description.get_text(" ", strip=True)
        records.append(record)
    return records


def parse_detail(page: str, notice: dict[str, Any], detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    heading = soup.select_one("#contenido h2, #leer h2, h2")
    if heading and heading.get_text(" ", strip=True):
        notice["titulo"] = heading.get_text(" ", strip=True)
    exposure = soup.select_one(".fechas-exposicion")
    if exposure:
        match = re.search(r"desde el día\s+(\d{1,2}/\d{1,2}/\d{4})", exposure.get_text(" ", strip=True), re.I)
        if match:
            notice["fecha_publicacion"] = _iso(match.group(1))
    notice["documento_id"] = notice.get("documento_id") or re.search(r"[?&]id=(\d+)", detail_url).group(1)
    notice["adjuntos"] = []
    for anchor in soup.select('a[href*="documento.aspx"]'):
        href = urljoin(detail_url, anchor.get("href", ""))
        label = anchor.get_text(" ", strip=True) or anchor.get("title", "").strip()
        if not label:
            parent = anchor.find_parent(class_=re.compile("adjunto"))
            label_node = parent.select_one(".adjunto-titulo") if parent else None
            label = label_node.get_text(" ", strip=True) if label_node else ""
        notice["adjuntos"].append({"titulo": label or None, "url": href})
    return notice


def parse_municipal_web_detail(page: str, notice: dict[str, Any], detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    article = soup.select_one(".asset-full-content, .journal-content-article")
    if article:
        description = article.get_text(" ", strip=True)
        if description and description != notice.get("titulo"):
            notice["descripcion"] = description
    notice["adjuntos"] = []
    for anchor in soup.select(".asset-full-content a[href], .journal-content-article a[href]"):
        href = urljoin(detail_url, anchor.get("href", ""))
        if urlparse(href).hostname not in {"www.belverdecinca.es", "belverdecinca.sedipualba.es"}:
            continue
        label = anchor.get_text(" ", strip=True) or anchor.get("title", "").strip()
        notice["adjuntos"].append({"titulo": label or None, "url": href})
    return notice


def _form_data(soup: BeautifulSoup) -> dict[str, str]:
    form = soup.find("form")
    if form is None:
        raise ValueError("archive page has no public search form")
    data = {field.get("name"): field.get("value", "") for field in form.select('input[name]')}
    for select in form.select("select[name]"):
        selected = select.select_one("option[selected]") or select.select_one("option")
        data[select["name"]] = selected.get("value", "") if selected else ""
    return data


def _years(soup: BeautifulSoup) -> list[str]:
    select = soup.select_one(f'select[name="{YEAR_FIELD}"]')
    if not select:
        raise ValueError("archive page does not expose its year archive selector")
    return [option.get("value", "") for option in select.select("option") if re.fullmatch(r"\d{4}", option.get("value", ""))]


def _postback(session: requests.Session, url: str, page: str, target: str, value: str) -> str:
    soup = BeautifulSoup(page, "html.parser")
    data = _form_data(soup)
    data["__EVENTTARGET"] = target
    data["__EVENTARGUMENT"] = ""
    data[target] = value
    response = session.post(url, data=data, timeout=40)
    response.raise_for_status()
    return response.text


class BelverDeCincaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.belverdecinca.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        seen: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False

        def get_page(url: str) -> str:
            nonlocal pages_visited
            response = session.get(url, timeout=40)
            response.raise_for_status()
            pages_visited += 1
            return response.text

        # Current notices and RSS are a single official board. The listing is
        # authoritative and RSS is used as a discoverable mirror/check.
        active_html = get_page(board_url or ACTIVE_BOARD)
        active_soup = BeautifulSoup(active_html, "html.parser")
        active_rows = parse_listing(active_html, board_url or ACTIVE_BOARD)
        if not active_rows and not active_soup.select("table"):
            raise ValueError(f"public board response is not a notice listing: {board_url or ACTIVE_BOARD}")
        for row in active_rows:
            seen[row["id"]] = row

        # The public archive is exposed by the board's "Obtener certificados"
        # link. It has a year selector and a page selector; query every year and
        # every page option without subject/date filtering.
        archive_html = get_page(ARCHIVE_BOARD)
        years = _years(BeautifulSoup(archive_html, "html.parser"))
        if not years:
            truncated = True
        for year in years:
            try:
                year_html = _postback(session, ARCHIVE_BOARD, archive_html, YEAR_FIELD, year)
                pages_visited += 1
                year_soup = BeautifulSoup(year_html, "html.parser")
                page_values = [opt.get("value", "") for opt in year_soup.select(f'select[name="{PAGE_FIELD}"] option')]
                if not page_values:
                    # Most years have fewer than the board's page size, so the
                    # page selector is absent. Parse that single result page;
                    # an empty result has no table but must confirm the year.
                    selected_year = year_soup.select_one(f'select[name="{YEAR_FIELD}"] option[selected]')
                    if not selected_year or selected_year.get("value") != year:
                        raise ValueError(f"archive year {year} was not applied")
                    if year_soup.select("table.gridview"):
                        for row in parse_listing(year_html, ARCHIVE_BOARD):
                            seen.setdefault(row["id"], row)
                    continue
                seen_page_ids: set[frozenset[str]] = set()
                for page_index, page_value in enumerate(page_values):
                    if page_index == 0:
                        listing_html = year_html
                    else:
                        listing_html = _postback(session, ARCHIVE_BOARD, year_html, PAGE_FIELD, page_value)
                        pages_visited += 1
                    rows = parse_listing(listing_html, ARCHIVE_BOARD)
                    page_ids = frozenset(row["id"] for row in rows)
                    if page_ids in seen_page_ids:
                        truncated = True
                        break
                    seen_page_ids.add(page_ids)
                    for row in rows:
                        seen.setdefault(row["id"], row)
                    if page_index and not rows:
                        truncated = True
                        break
            except Exception:
                truncated = True

        # The municipal website also maintains a separate legacy tablon list.
        # Its current public page exposes 13 items and disabled pagination; any
        # newly enabled pager without a crawlable next URL is a coverage gap.
        try:
            web_html = get_page(MUNICIPAL_WEB_BOARD)
            web_soup = BeautifulSoup(web_html, "html.parser")
            web_rows = parse_municipal_web_listing(web_html)
            pager_links = web_soup.select(".lfr-pagination a")
            enabled_pager = [a for a in pager_links if "disabled" not in (a.parent.get("class") or []) and a.get("href") not in (None, "", "javascript:;")]
            if pager_links and enabled_pager:
                truncated = True
            elif any("Siguiente" in a.get_text(" ", strip=True) and "disabled" not in (a.parent.get("class") or []) for a in pager_links):
                truncated = True
            for row in web_rows:
                seen.setdefault(row["id"], row)
        except Exception:
            truncated = True

        # Resolve each official notice page for attachment links and the exact
        # published title/date. Retain list metadata if an individual detail
        # page is temporarily unavailable and mark the union incomplete.
        for row in list(seen.values()):
            try:
                detail_html = get_page(row["url"])
                if row.get("fuente") == "web_municipal":
                    parse_municipal_web_detail(detail_html, row, row["url"])
                else:
                    parse_detail(detail_html, row, row["url"])
            except Exception:
                truncated = True
                row.setdefault("adjuntos", [])
        return BoardResult(board_url=board_url or ACTIVE_BOARD, anuncios=list(seen.values()), clicks=pages_visited, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "SIUa is an official planning viewer/data service, not a public feed of municipal project records; planning notices are captured from the municipal board."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No public register of granted permits was verified."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
