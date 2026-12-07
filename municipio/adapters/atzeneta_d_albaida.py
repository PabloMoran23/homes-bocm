"""Read Atzeneta d'Albaida's public Sedipualba notice board and projects."""
from __future__ import annotations

import json
import re
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult


BOARD_URL = "https://atzenetadalbaida.sede.dival.es/tablondeanuncios/default.aspx"
RSS_URL = "https://atzenetadalbaida.sede.dival.es/tablondeanuncios/tablon_rss.aspx"
BASE_URL = "https://atzenetadalbaida.sede.dival.es/"
USER_AGENT = "homes-municipio-atzeneta-d-albaida/1.0"
PAGE_SELECTOR = "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"
_DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{4})(?!\d)")
_NOTICE_ID = re.compile(r"[?&]id=(\d+)")


def _iso_date(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    try:
        day, month, year = (int(part) for part in match.groups())
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def parse_listing(page: str, page_url: str = BOARD_URL) -> tuple[list[dict[str, Any]], list[str]]:
    """Return visible board rows and archive page selector values."""
    soup = BeautifulSoup(page, "html.parser")
    rows: list[dict[str, Any]] = []
    for tr in soup.select("table.gridview tr"):
        anchor = tr.select_one('a[href*="anuncio.aspx?id="]')
        if not anchor:
            continue
        href = urljoin(page_url, anchor.get("href", ""))
        if urlparse(href).hostname != urlparse(BOARD_URL).hostname:
            continue
        id_match = _NOTICE_ID.search(href)
        if not id_match:
            continue
        cells = tr.find_all("td", recursive=False)
        title = ""
        if len(cells) >= 3:
            title = cells[-1].get_text(" ", strip=True)
        if not title:
            image = tr.select_one("img[alt]")
            title = image.get("alt", "").strip() if image else ""
        title = re.sub(r"\s+", " ", title)
        if not title:
            continue
        date_text = " ".join(span.get_text(" ", strip=True) for span in tr.select("span"))
        if not date_text and len(cells) >= 2:
            date_text = cells[1].get_text(" ", strip=True)
        # _DATE captures tuples; use the raw text to preserve explicit dates.
        raw_dates = [f"{d}/{m}/{y}" for d, m, y in _DATE.findall(date_text)]
        rows.append({
            "id": f"sedipualba-46003-{id_match.group(1)}",
            "fuente": "sedipualba",
            "documento_id": id_match.group(1),
            "url": href,
            "titulo": title,
            "fecha_publicacion": _iso_date(raw_dates[0]) if raw_dates else None,
            "fecha_fin": _iso_date(raw_dates[1]) if len(raw_dates) > 1 else None,
        })
    pages = [
        option.get("value", "")
        for option in soup.select(f'select[name="{PAGE_SELECTOR}"] option')
        if option.get("value", "") and not option.has_attr("selected")
    ]
    return rows, pages


def parse_detail(page: str, notice: dict[str, Any], page_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    content = soup.select_one("#contenido #leer")
    if content is None:
        raise ValueError(f"Not a Sedipualba notice detail page: {page_url}")
    heading = content.find("h2")
    if heading and heading.get_text(" ", strip=True):
        notice["titulo"] = heading.get_text(" ", strip=True)
    body = content.find("div", style=lambda value: value and "background-color" in value)
    if body:
        description = re.sub(r"\s+", " ", body.get_text(" ", strip=True))
        if description:
            notice["descripcion"] = description
            case = re.search(r"\b(?:expediente|expte\.?|expedient)\s*(?:n[úu]m(?:ero)?\.?\s*)?[:#-]?\s*([\w./-]+)", description, re.I)
            if case:
                notice["expediente"] = case.group(1).rstrip(".,;")
    seal = content.select_one('[id$="lblFechaHoraSello"]')
    if seal:
        seal_date = _iso_date(seal.get_text(" ", strip=True))
        if seal_date:
            notice["fecha_sello"] = seal_date
    attachments = []
    for item in content.select(".adjunto"):
        link = item.select_one('a[href]')
        title = item.select_one(".adjunto-titulo")
        href = (link.get("href") if link else None) or item.get("data-clickable-url")
        if href:
            attachments.append({
                "titulo": title.get_text(" ", strip=True) if title else "",
                "url": urljoin(page_url, href),
            })
    if attachments:
        notice["adjuntos"] = attachments
    return notice


def _form_values(soup: BeautifulSoup) -> dict[str, str]:
    form = soup.find("form")
    if form is None:
        raise ValueError("Notice board page has no public search form")
    data = {field.get("name"): field.get("value", "") for field in form.select("input[name]")}
    for select in form.select("select[name]"):
        selected = select.find("option", selected=True)
        data[select["name"]] = selected.get("value", "") if selected else ""
    for field in form.select("textarea[name]"):
        data[field["name"]] = field.get_text()
    return data


class AtzenetaDAlbaidaAdapter(AyuntamientoAdapter):
    """Municipal Sedipualba reader; captures notices without content filters."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or BASE_URL)
        self._session_factory: Callable[[], Any] = requests.Session

    @staticmethod
    def _request(session: Any, url: str, data: dict[str, str] | None = None) -> str:
        headers = {"User-Agent": USER_AGENT}
        response = session.post(url, data=data, headers=headers, timeout=30) if data is not None else session.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        return response.text

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = self._session_factory()
        active_url = board_url
        active_html = self._request(session, active_url)
        active, _ = parse_listing(active_html, active_url)
        if not active:
            raise ValueError(f"No notices found in public municipal board: {active_url}")

        truncated = False
        try:
            rss_xml = self._request(session, RSS_URL)
            root = ElementTree.fromstring(rss_xml)
            for item in root.findall(".//item"):
                title = (item.findtext("title") or "").strip()
                href = (item.findtext("link") or "").strip()
                id_match = _NOTICE_ID.search(href)
                if not id_match or not title:
                    continue
                active.append({
                    "id": f"sedipualba-46003-{id_match.group(1)}",
                    "fuente": "sedipualba",
                    "documento_id": id_match.group(1),
                    "url": href,
                    "titulo": title,
                    "fecha_publicacion": parsedate_to_datetime(item.findtext("pubDate")).date().isoformat() if item.findtext("pubDate") else None,
                })
        except Exception:
            # The HTML list remains usable, but the official RSS mirror is a
            # separate exposed feed and its failure is a coverage gap.
            truncated = True

        archive_url = urljoin(active_url, "default.aspx?pub=false")
        archive_html = self._request(session, archive_url)
        archive, page_values = parse_listing(archive_html, archive_url)
        advertised_archive_pages = 1 + len(page_values)
        by_id: dict[str, dict[str, Any]] = {row["id"]: row for row in active}
        for row in archive:
            by_id.setdefault(row["id"], row)

        previous_ids = {row["id"] for row in archive}
        archive_requests = 0
        for page_value in page_values:
            data = _form_values(BeautifulSoup(archive_html, "html.parser"))
            data[PAGE_SELECTOR] = page_value
            data["__EVENTTARGET"] = PAGE_SELECTOR
            data["__EVENTARGUMENT"] = ""
            archive_requests += 1
            try:
                next_html = self._request(session, archive_url, data)
            except Exception:
                truncated = True
                break
            next_rows, _ = parse_listing(next_html, archive_url)
            new_ids = {row["id"] for row in next_rows} - previous_ids
            if not next_rows or not new_ids:
                # The public archive currently responds with its first page
                # after a page-selector postback; do not claim completeness.
                truncated = True
                break
            for row in next_rows:
                by_id.setdefault(row["id"], row)
            previous_ids.update(new_ids)
            archive_html = next_html
            _, page_values = parse_listing(archive_html, archive_url)

        # Each notice has a stable municipality-scoped identifier and a public
        # detail URL. Keep the listing record if a detail page fails, but mark
        # the board partial because its description/attachments were missed.
        for notice in list(by_id.values()):
            try:
                detail_html = self._request(session, notice["url"])
                parse_detail(detail_html, notice, notice["url"])
            except Exception:
                truncated = True
        self._last_capture = {
            "feeds": [active_url, archive_url, RSS_URL],
            "pages_visited": {"active": 1, "archive": 1 + archive_requests, "archive_pages_advertised": advertised_archive_pages},
            "rows": len(by_id),
        }
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=archive_requests, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def _planning_records(self) -> list[dict[str, Any]]:
        result = self.read_anuncios(BOARD_URL)
        records: dict[str, dict[str, Any]] = {}
        for notice in result.anuncios:
            content = f"{notice.get('titulo', '')} {notice.get('descripcion', '')}".casefold()
            if not any(term in content for term in ("planeamiento", "pla general", "normas subsidiarias", "modificació puntual", "modificacion puntual", "urbanística", "urbanistica")):
                continue
            identity = notice["documento_id"]
            records[identity] = {
                "id": f"atzeneta-plan-{identity}",
                "municipio": "Atzeneta d'Albaida",
                "codigo_ine": "46003",
                "titulo": notice["titulo"],
                "tipo": "información pública urbanística",
                "fecha_publicacion": notice.get("fecha_publicacion"),
                "url": notice["url"],
                "source": "ayuntamiento",
                "origen": "tablon_municipal_planeamiento",
                "descripcion": notice.get("descripcion"),
                "documentos": notice.get("adjuntos", []),
                "publication_ready": False,
                "geometry_status": "unavailable",
            }
        return list(records.values())

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
