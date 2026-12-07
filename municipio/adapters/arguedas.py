"""Read the Arguedas Sedipualb@ notice board and its public archive."""
from __future__ import annotations

import re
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

BASE = "https://sedeelectronica.arguedas.es/tablondeanuncios/"
CURRENT_URL = urljoin(BASE, "default.aspx")
ARCHIVE_URL = CURRENT_URL + "?pub=false"
RSS_URL = urljoin(BASE, "tablon_rss.aspx")
_PAGE_SELECT = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
_YEAR_SELECT = "ctl00$ctl00$cphM$cph$ddlAño"
_SEARCH_BUTTON = "ctl00$ctl00$cphM$cph$btnBuscar"
_PAGE_RE = re.compile(r"Página\s+(\d+)\s+de\s+(\d+)", re.I)
_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_ID = re.compile(r"[?&]id=(\d+)", re.I)


def _iso(value: str) -> str | None:
    match = _DMY.search(value)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_listing(page: str, list_url: str = CURRENT_URL) -> tuple[list[dict[str, Any]], int]:
    """Return notice rows and the total page count shown by the official list."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table.gridview")
    if table is None:
        if "no se han encontrado anuncios" in soup.get_text(" ", strip=True).lower():
            return [], 1
        raise ValueError(f"No official notice grid in {list_url}")
    rows: list[dict[str, Any]] = []
    for row in table.select("tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        if len(cells) < 3:
            continue
        link = cells[0].select_one("a[href]")
        if not link:
            continue
        detail_url = urljoin(list_url, link["href"])
        match = _ID.search(detail_url)
        title = cells[2].get_text(" ", strip=True)
        if not match or not title:
            continue
        dates = _DMY.findall(cells[1].get_text(" ", strip=True))
        parsed_dates = []
        for day, month, year in dates[:2]:
            parsed_dates.append(_iso(f"{day}/{month}/{year}"))
        rows.append({
            "id": f"arguedas-sedipualba-{match.group(1)}",
            "fuente": "sedipualba_arguedas",
            "fuente_id": match.group(1),
            "sede": "sedeelectronica.arguedas.es",
            "titulo": title,
            "url": detail_url,
            "fecha_publicacion": parsed_dates[0] if parsed_dates else None,
            "fecha_fin": parsed_dates[1] if len(parsed_dates) > 1 else None,
        })

    total_pages = 1
    page_select = soup.find("select", attrs={"name": _PAGE_SELECT})
    if page_select:
        options = [option.get_text(" ", strip=True) for option in page_select.select("option")]
        matches = [_PAGE_RE.search(option) for option in options]
        totals = {int(match.group(2)) for match in matches if match}
        if len(totals) != 1:
            raise ValueError(f"Unrecognized archive pagination in {list_url}")
        total_pages = totals.pop()
    return rows, total_pages


def parse_detail(page: str, record: dict[str, Any]) -> dict[str, Any]:
    """Add metadata explicitly exposed by the official notice detail page."""
    soup = BeautifulSoup(page, "html.parser")
    lines = [" ".join(text.split()) for text in soup.stripped_strings]
    text = "\n".join(lines)
    code = re.search(r"Código de anuncio:\s*(\d+)", text, re.I)
    if code:
        record["expediente"] = code.group(1)
    exposed = re.search(r"Expuesto anteriormente desde el día\s+(\d{1,2}/\d{1,2}/\d{4})\s+al\s+(\d{1,2}/\d{1,2}/\d{4})", text, re.I)
    if exposed:
        record["fecha_publicacion"] = _iso(exposed.group(1))
        record["fecha_fin"] = _iso(exposed.group(2))
    stamp = re.search(r"Sello de tiempo\s+(\d{1,2}/\d{1,2}/\d{4})(?:\s+(\d{1,2}:\d{2}))?", text, re.I)
    if stamp:
        record["fecha_publicacion"] = record.get("fecha_publicacion") or _iso(stamp.group(1))
        if stamp.group(2):
            hour, minute = stamp.group(2).split(":")
            record["sello_tiempo"] = f"{_iso(stamp.group(1))}T{int(hour):02d}:{minute}"
    attachments = []
    for anchor in soup.select("a[href]"):
        url = urljoin(record["url"], anchor["href"])
        parsed = urlparse(url)
        if parsed.hostname != "sedeelectronica.arguedas.es" or "/tablondeanuncios/documento.aspx" not in parsed.path:
            continue
        label = anchor.get_text(" ", strip=True)
        if not label:
            label = record["titulo"]
        if not any(item["url"] == url for item in attachments):
            attachments.append({"titulo": label, "url": url})
    if attachments:
        record["adjuntos"] = attachments
    # No category/procedure/description is present in this platform's public
    # listing or detail markup; do not infer them from the notice title.
    return record


def parse_rss(page: str) -> list[dict[str, Any]]:
    root = ElementTree.fromstring(page)
    records = []
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        match = _ID.search(url)
        if not title or not match or urlparse(url).hostname != "sedeelectronica.arguedas.es":
            continue
        published = None
        raw_date = item.findtext("pubDate")
        if raw_date:
            try:
                published = parsedate_to_datetime(raw_date).date().isoformat()
            except (TypeError, ValueError, OverflowError):
                pass
        records.append({
            "id": f"arguedas-sedipualba-{match.group(1)}",
            "fuente": "sedipualba_arguedas",
            "fuente_id": match.group(1),
            "sede": "sedeelectronica.arguedas.es",
            "titulo": title,
            "url": url,
            "fecha_publicacion": published,
        })
    return records


class ArguedasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.arguedas.es")

    def _save_evidence(self, name: str, content: str) -> None:
        directory = self.config.get("evidence_dir")
        if not directory:
            return
        path = Path(directory) / "arguedas_source_pages" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def _new_session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-arguedas/1.0"})
        return session

    @staticmethod
    def _form_payload(current_html: str) -> dict[str, str]:
        soup = BeautifulSoup(current_html, "html.parser")
        form = soup.select_one("form")
        if form is None:
            raise ValueError("Archive page lost its search form")
        payload: dict[str, str] = {}
        for field in form.select("input[name], select[name], textarea[name]"):
            name = field.get("name")
            if not name:
                continue
            if field.name == "select":
                selected = field.select_one("option[selected]") or field.select_one("option")
                payload[name] = selected.get("value", "") if selected else ""
            elif field.name == "input" and field.get("type", "").lower() in {"submit", "button", "image"}:
                continue
            else:
                payload[name] = field.get("value", "")
        return payload

    @staticmethod
    def _year_values(page: str) -> list[str]:
        soup = BeautifulSoup(page, "html.parser")
        selector = soup.find("select", attrs={"name": _YEAR_SELECT})
        if not selector:
            return []
        return [option.get("value", "") for option in selector.select("option") if option.get("value", "").isdigit()]

    @staticmethod
    def _post_year(session: requests.Session, url: str, current_html: str, year: str) -> str:
        payload = ArguedasAyuntamientoAdapter._form_payload(current_html)
        payload.update({
            "__EVENTTARGET": "",
            "__EVENTARGUMENT": "",
            _YEAR_SELECT: year,
            _SEARCH_BUTTON: "Buscar",
        })
        response = session.post(url, data=payload, timeout=30)
        response.raise_for_status()
        return response.text

    @staticmethod
    def _post_page(session: requests.Session, url: str, current_html: str, page_number: int) -> str:
        payload = ArguedasAyuntamientoAdapter._form_payload(current_html)
        payload.update({
            "__EVENTTARGET": _PAGE_SELECT,
            "__EVENTARGUMENT": "",
            _PAGE_SELECT: str(page_number),
        })
        response = session.post(url, data=payload, timeout=30)
        response.raise_for_status()
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = self._new_session()
        rows_by_id: dict[str, dict[str, Any]] = {}
        truncated = False
        list_sources = [("current", CURRENT_URL, False), ("archive", ARCHIVE_URL, True)]
        lists_succeeded = 0
        page_transitions = 0

        archive_seed: str | None = None
        archive_years: list[str] = []
        for list_name, list_url, paginated in list_sources:
            try:
                response = session.get(list_url, timeout=30)
                response.raise_for_status()
                page_html = response.text
            except requests.RequestException:
                truncated = True
                continue
            lists_succeeded += 1
            if list_name == "archive":
                archive_seed = page_html
                archive_years = self._year_values(page_html)
            page_number = 0
            max_pages = 100
            previous_page_ids: set[str] = set()
            while True:
                self._save_evidence(f"{list_name}_page_{page_number + 1:03d}.html", page_html)
                page_rows, total_pages = parse_listing(page_html, list_url)
                page_ids = {row["id"] for row in page_rows}
                if page_number and not page_ids.difference(previous_page_ids):
                    truncated = True
                    break
                for row in page_rows:
                    rows_by_id.setdefault(row["id"], row)
                previous_page_ids = page_ids
                if not paginated or page_number + 1 >= total_pages:
                    break
                if page_number + 1 >= max_pages:
                    truncated = True
                    break
                try:
                    page_html = self._post_page(session, list_url, page_html, page_number + 1)
                except requests.RequestException:
                    truncated = True
                    break
                except ValueError:
                    truncated = True
                    break
                page_number += 1
                page_transitions += 1
            if paginated and total_pages > max_pages:
                truncated = True

        # The unfiltered archive pager is capped at the newest records. The same
        # official form offers an all-years selector; enumerate every year and
        # deduplicate the union so older records are not lost to that cap.
        if archive_seed is not None and archive_years:
            for year in archive_years:
                try:
                    year_html = self._post_year(session, ARCHIVE_URL, archive_seed, year)
                    page_number = 0
                    previous_page_ids: set[str] = set()
                    while True:
                        self._save_evidence(f"archive_year_{year}_page_{page_number + 1:03d}.html", year_html)
                        year_rows, total_pages = parse_listing(year_html, ARCHIVE_URL)
                        page_ids = {row["id"] for row in year_rows}
                        if page_number and not page_ids.difference(previous_page_ids):
                            truncated = True
                            break
                        for row in year_rows:
                            rows_by_id.setdefault(row["id"], row)
                        previous_page_ids = page_ids
                        if page_number + 1 >= total_pages:
                            break
                        if page_number + 1 >= 100:
                            truncated = True
                            break
                        year_html = self._post_page(session, ARCHIVE_URL, year_html, page_number + 1)
                        page_number += 1
                        page_transitions += 1
                except (requests.RequestException, ValueError):
                    truncated = True
                    break
                page_transitions += 1

        try:
            response = session.get(RSS_URL, timeout=30)
            response.raise_for_status()
            self._save_evidence("rss.xml", response.text)
            for row in parse_rss(response.text):
                rows_by_id.setdefault(row["id"], row)
            lists_succeeded += 1
        except (requests.RequestException, ElementTree.ParseError):
            truncated = True

        if not lists_succeeded:
            raise requests.RequestException(f"Both public Arguedas notice lists failed: {board_url}")

        for index, row in enumerate(rows_by_id.values(), start=1):
            try:
                response = session.get(row["url"], timeout=30)
                response.raise_for_status()
                self._save_evidence(f"detail_{row['fuente_id']}.html", response.text)
                parse_detail(response.text, row)
            except (requests.RequestException, ValueError):
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows_by_id.values()), clicks=page_transitions, truncated=truncated)

    # These methods satisfy the portal interface; projects and licences are
    # explicitly disabled in this municipality's manifest.
    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
