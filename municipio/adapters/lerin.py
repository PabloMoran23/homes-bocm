"""Public notice board reader for Lerín's official Sedipualb@ board."""
from __future__ import annotations

import json
import re
import time
from datetime import date
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://sedeelectronica.lerin.es"
ACTIVE_URL = BASE + "/tablondeanuncios/default.aspx"
ARCHIVE_URL = ACTIVE_URL + "?pub=false"
RSS_URL = BASE + "/tablondeanuncios/tablon_rss.aspx"
USER_AGENT = "homes-municipio-lerin/1.0"
PAGE_SELECTOR = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
YEAR_SELECTOR = "ctl00$ctl00$cphM$cph$ddlAño"
AREA_SELECTOR = "ctl00$ctl00$cphM$cph$ddlArea"
SEARCH_BUTTON = "ctl00$ctl00$cphM$cph$btnBuscar"
_DATE_RANGE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\s*[-–]\s*(\d{1,2})/(\d{1,2})/(\d{4}))?")
_DOC_ID = re.compile(r"(?:\?|&)id=(\d+)")


def _iso(day: str, month: str, year: str) -> str | None:
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def parse_listing(page: str, page_url: str) -> list[dict[str, Any]]:
    """Parse all notice rows on one official list page; no subject filters."""
    soup = BeautifulSoup(page, "html.parser")
    records: list[dict[str, Any]] = []
    for row in soup.select("tr.clickable"):
        link = row.select_one('a[href*="anuncio.aspx?id="]')
        if not link:
            continue
        href = urljoin(page_url, link.get("href", ""))
        if urlparse(href).hostname != urlparse(BASE).hostname:
            continue
        match = _DOC_ID.search(href)
        if not match:
            continue
        cells = row.find_all("td", recursive=False)
        if len(cells) < 3:
            continue
        range_text = cells[1].get_text(" ", strip=True)
        dm = _DATE_RANGE.search(range_text)
        title = cells[-1].get_text(" ", strip=True)
        if not title:
            image = link.select_one("img[alt]")
            title = image.get("alt", "").strip() if image else ""
        if not title:
            continue
        dates = [None, None]
        if dm:
            dates[0] = _iso(*dm.group(1, 2, 3))
            if dm.group(4):
                dates[1] = _iso(*dm.group(4, 5, 6))
        # Sedipualb@ exposes an official area filter and may expose category
        # text in row metadata; retain it when present, otherwise leave blank.
        category = ""
        for node in row.select("[data-area], .area, .categoria, .category"):
            category = node.get("data-area") or node.get_text(" ", strip=True)
            if category:
                break
        notice_id = match.group(1)
        records.append({
            "id": "lerin-sedipualba-" + notice_id,
            "fuente": "sedipualba_lerin",
            "sede": urlparse(BASE).hostname,
            "documento_id": notice_id,
            "url": href,
            "titulo": title,
            "fecha_publicacion": dates[0],
            "fecha_fin": dates[1],
            "categoria": category or None,
            "descripcion": None,
            "expediente": None,
            "procedimiento": None,
            "adjuntos": [],
        })
    return records


def enrich_detail(record: dict[str, Any], page: str, detail_url: str) -> dict[str, Any]:
    """Add category/procedure and document links explicitly published in detail."""
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    code = re.search(r"C[oó]digo\s+de\s+anuncio\s*:\s*(\S+)", text, re.I)
    if code:
        record["codigo_anuncio"] = code.group(1)
    date_line = re.search(r"Expuesto anteriormente desde el d[ií]a\s+(.+?)\s+al\s+(.+?)\s+", text, re.I)
    if date_line:
        for source_date, key in ((date_line.group(1), "fecha_publicacion"), (date_line.group(2), "fecha_fin")):
            d = _DATE_RANGE.search(source_date)
            if d:
                record[key] = _iso(*d.group(1, 2, 3))
    attachments = []
    for link in soup.select('a[href*="documento.aspx"]'):
        href = urljoin(detail_url, link.get("href", ""))
        if urlparse(href).hostname != urlparse(BASE).hostname:
            continue
        container = link.find_parent(class_="adjunto")
        title = container.select_one(".adjunto-titulo") if container else None
        label = title.get_text(" ", strip=True) if title else link.get_text(" ", strip=True)
        image = link.select_one("img[alt]")
        if not label and image:
            label = image.get("alt", "").strip()
        attachments.append({"titulo": label or None, "url": href})
    record["adjuntos"] = list({item["url"]: item for item in attachments}.values())
    # Keep nonempty visible notice text as a source description, while avoiding
    # copying site chrome or treating inferred content as a procedure.
    summary = re.search(r"Documentos del anuncio\s*(.*?)\s*(?:Orden de publicación|Sello de tiempo|Certificado de publicación)", text, re.I)
    if summary and summary.group(1).strip() != record.get("titulo"):
        record["descripcion"] = summary.group(1).strip() or None
    return record


def _form_data(soup: BeautifulSoup) -> dict[str, str]:
    return {str(node.get("name")): str(node.get("value") or "") for node in soup.select('input[type="hidden"][name]')}


class LerinAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads current and retired notice lists, then enriches each notice detail."""

    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or BASE)

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        base_url = board_url if board_url.rstrip("/").endswith("default.aspx") else ACTIVE_URL
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        pages_visited = 0
        evidence = Path(self.config.get("evidence_dir", "")) if self.config.get("evidence_dir") else None
        if evidence:
            (evidence / "pages").mkdir(parents=True, exist_ok=True)

        def save(name: str, body: str) -> None:
            if evidence:
                (evidence / "pages" / name).write_text(body, encoding="utf-8")

        def fetch_list(url: str, year: str | None = None) -> tuple[str, BeautifulSoup]:
            nonlocal pages_visited
            response = session.get(url, timeout=40)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(BASE).hostname:
                raise ValueError(f"Unexpected redirect from official notice board: {response.url}")
            pages_visited += 1
            soup = BeautifulSoup(response.text, "html.parser")
            key = "active" if "pub=false" not in url else f"archive-{year or 'all'}-{pages_visited}"
            save(f"{key}.html", response.text)
            return response.text, soup

        def postback(url: str, soup: BeautifulSoup, target: str, value: str, year: str = "") -> tuple[str, BeautifulSoup]:
            nonlocal pages_visited
            data = _form_data(soup)
            # ASP.NET Web Forms expects the current values of every select,
            # including the archive's month filter, on each dropdown event.
            for select in soup.select("select[name]"):
                selected = select.select_one("option[selected]") or select.select_one("option")
                data[str(select.get("name"))] = str(selected.get("value") or "") if selected else ""
            data.update({"__EVENTTARGET": target, "__EVENTARGUMENT": "", target: value})
            if target != YEAR_SELECTOR and soup.select_one(f'select[name="{YEAR_SELECTOR}"]'):
                data[YEAR_SELECTOR] = year
            if AREA_SELECTOR in {node.get("name") for node in soup.select("select[name]")}:
                data[AREA_SELECTOR] = ""  # Every published category remains in scope.
            response = session.post(url, data=data, timeout=40)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(BASE).hostname:
                raise ValueError(f"Unexpected redirect from official notice board: {response.url}")
            pages_visited += 1
            page = response.text
            next_soup = BeautifulSoup(page, "html.parser")
            save(f"archive-{year or 'all'}-{pages_visited}.html", page)
            return page, next_soup

        def search_archive(url: str, soup: BeautifulSoup, year: str) -> tuple[str, BeautifulSoup]:
            nonlocal pages_visited
            data = _form_data(soup)
            for select in soup.select("select[name]"):
                selected = select.select_one("option[selected]") or select.select_one("option")
                data[str(select.get("name"))] = str(selected.get("value") or "") if selected else ""
            data[YEAR_SELECTOR] = year
            data[AREA_SELECTOR] = ""
            data[SEARCH_BUTTON] = "Buscar"
            response = session.post(url, data=data, timeout=40)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(BASE).hostname:
                raise ValueError(f"Unexpected redirect from official notice board: {response.url}")
            pages_visited += 1
            page = response.text
            next_soup = BeautifulSoup(page, "html.parser")
            save(f"archive-{year}-search.html", page)
            return page, next_soup

        try:
            # Current published notices.
            text, soup = fetch_list(base_url)
            if "Anuncios publicados" not in soup.get_text(" ", strip=True):
                raise ValueError("Response is not the official public notice list")
            for item in parse_listing(text, base_url):
                records.setdefault(item["id"], item)
            # The municipality also exposes an official RSS list. It is usually
            # a recent subset of the live board, but include it in the union.
            response = session.get(RSS_URL, timeout=40)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(BASE).hostname:
                raise ValueError(f"Unexpected redirect from official RSS: {response.url}")
            pages_visited += 1
            save("notices-rss.xml", response.text)
            try:
                rss = ElementTree.fromstring(response.text)
            except ElementTree.ParseError as exc:
                raise ValueError(f"Official notice RSS is not valid XML: {exc}") from exc
            for item in rss.findall(".//item"):
                link = (item.findtext("link") or "").strip()
                title = (item.findtext("title") or "").strip()
                match = _DOC_ID.search(link)
                if not match or not title:
                    continue
                notice_id = match.group(1)
                pub_date = item.findtext("pubDate")
                try:
                    published = parsedate_to_datetime(pub_date).date().isoformat() if pub_date else None
                except (TypeError, ValueError, OverflowError):
                    published = None
                records.setdefault("lerin-sedipualba-" + notice_id, {
                    "id": "lerin-sedipualba-" + notice_id,
                    "fuente": "sedipualba_lerin", "sede": urlparse(BASE).hostname,
                    "documento_id": notice_id, "url": urljoin(RSS_URL, link), "titulo": title,
                    "fecha_publicacion": published, "fecha_fin": None, "categoria": None,
                    "descripcion": None, "expediente": None, "procedimiento": None,
                    "adjuntos": [],
                })
            # Public archive of retired notices, exposed by the board itself.
            text, soup = fetch_list(ARCHIVE_URL, "all")
            year_select = soup.select_one(f'select[name="{YEAR_SELECTOR}"]')
            if not year_select:
                raise ValueError("Official retired-notice archive has no year selector")
            years = [opt.get("value", "") for opt in year_select.select("option") if opt.get("value")]
            if not years:
                years = [""]
            for year in years:
                try:
                    text, soup = postback(ARCHIVE_URL, soup, YEAR_SELECTOR, year, year)
                    text, soup = search_archive(ARCHIVE_URL, soup, year)
                    page_select = soup.select_one(f'select[name="{PAGE_SELECTOR}"]')
                    if page_select is None and not soup.select('a[href*="anuncio.aspx?id="]'):
                        # The selected year has no retired notices. The archive
                        # confirms this with an empty result and no pager.
                        if year != years[-1]:
                            text, soup = fetch_list(ARCHIVE_URL, "all")
                        continue
                    page_options = [o.get("value", "") for o in page_select.select("option")] if page_select else [""]
                    seen_signatures: set[tuple[str, ...]] = set()
                    for page_index, page_value in enumerate(page_options):
                        if page_index:
                            text, soup = postback(ARCHIVE_URL, soup, PAGE_SELECTOR, page_value, year)
                        signature = tuple(r["id"] for r in parse_listing(text, ARCHIVE_URL))
                        if not signature or signature in seen_signatures:
                            truncated = True
                            break
                        seen_signatures.add(signature)
                        for item in parse_listing(text, ARCHIVE_URL):
                            records.setdefault(item["id"], item)
                        # The postback response carries fresh viewstate for next page.
                    # Reset to archive's unfiltered page before selecting next year.
                    if year != years[-1]:
                        text, soup = fetch_list(ARCHIVE_URL, "all")
                except (requests.RequestException, ValueError, KeyError) as exc:
                    truncated = True
                    if evidence:
                        (evidence / "capture-errors.txt").write_text(f"archive year {year}: {type(exc).__name__}: {exc}\n", encoding="utf-8")
                    continue
        except (requests.RequestException, ValueError) as exc:
            raise RuntimeError(f"Official Lerín notice board unavailable: {type(exc).__name__}: {exc}") from exc

        # Enrich from each notice's official document page, retaining all list
        # rows even when an individual detail request fails.
        for rec in list(records.values()):
            detail_url = rec["url"]
            try:
                response = session.get(detail_url, timeout=40)
                response.raise_for_status()
                if urlparse(response.url).hostname != urlparse(BASE).hostname:
                    raise ValueError("notice detail redirected outside official sede")
                parsed = BeautifulSoup(response.text, "html.parser")
                if rec["documento_id"] not in parsed.get_text(" ", strip=True):
                    raise ValueError("notice detail did not verify its source identifier")
                enrich_detail(rec, response.text, detail_url)
                save(f"notice-{rec['documento_id']}.html", response.text)
            except (requests.RequestException, ValueError):
                truncated = True
            time.sleep(float(self.config.get("request_delay_s", 0.05)))
        # Store a bounded provenance report alongside captured source pages.
        if evidence:
            (evidence / "capture.json").write_text(json.dumps({
                "board_url": board_url, "pages_visited": pages_visited,
                "rows": len(records), "truncated": truncated,
                "ids": sorted(records),
            }, ensure_ascii=False, indent=2), encoding="utf-8")
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=max(0, pages_visited - 1), truncated=truncated)

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified municipal planning-project inventory")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
