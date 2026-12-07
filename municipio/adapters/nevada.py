"""Municipal planning placeholder and union reader for Nevada notice boards."""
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
from municipio.gestiona_board import BoardResult, read_board


MIRROR_URL = "https://moad.dipgra.es/moad/Gtablon_web-moad/index.htm?codOrganismo=TA903"
USER_AGENT = "homes-municipio-nevada/1.0"
WEB_ANNOUNCEMENTS_URL = "https://www.nevada.es/participacion/anuncios/"
SPANISH_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}


def _iso(value: str) -> str | None:
    value = value.strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _web_iso(value: str) -> str | None:
    match = re.search(r"(\d{1,2})\s+([a-záéíóú]+)\s+(\d{4})", value, re.I)
    if not match:
        return _iso(value)
    day, month_name, year = match.groups()
    month = SPANISH_MONTHS.get(month_name.lower())
    if not month:
        return None
    try:
        return datetime(int(year), month, int(day)).date().isoformat()
    except ValueError:
        return None


def parse_web_announcements(page: str, source_url: str = WEB_ANNOUNCEMENTS_URL) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    rows = {}
    for item in soup.select("ul.listado li"):
        anchor = item.select_one("a.enlace_elemento[href]")
        title_node = item.select_one(".titulo_elemento")
        if not anchor or not title_node:
            continue
        title = title_node.get_text(" ", strip=True)
        detail_url = urljoin(source_url, anchor["href"])
        published = _web_iso((item.select_one(".fecha_elemento").get_text(" ", strip=True)
                              if item.select_one(".fecha_elemento") else ""))
        identity = detail_url.split("?", 1)[0]
        key = "nevada-web-anuncio-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        row: dict[str, Any] = {
            "id": key, "fuente": "web_municipal", "sede": "www.nevada.es",
            "url": detail_url, "titulo": title,
        }
        if published:
            row["fecha_publicacion"] = published
        rows.setdefault(key, row)
    return list(rows.values())


def parse_moad_rows(page: str, source_url: str = MIRROR_URL) -> list[dict[str, Any]]:
    """Parse rows if the MOAD public result table is rendered in its response."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table[id^='idBandejaAnuncios:'][id$=':tb']")
    if table is None:
        table = soup.select_one("#idBandejaAnuncios\\:j_id104")
    if table is None:
        return []
    rows: dict[str, dict[str, Any]] = {}
    for tr in table.select("tbody tr"):
        cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"], recursive=False)]
        if not any(cells):
            continue
        links = [urljoin(source_url, a["href"]) for a in tr.select("a[href]")]
        number = cells[0] if cells else ""
        title = cells[3] if len(cells) > 3 else ""
        if not title:
            title = next((c for c in cells if c and c != number), "")
        if not title:
            continue
        detail_url = links[0] if links else source_url
        identity = number or detail_url
        key = "moad-nevada-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        row: dict[str, Any] = {
            "id": key,
            "fuente": "moad_dipgra",
            "sede": "moad.dipgra.es",
            "url": detail_url,
            "titulo": title,
        }
        if number:
            row["numero_anuncio"] = number
        if len(cells) > 1 and _iso(cells[1]):
            row["fecha_publicacion"] = _iso(cells[1])
        if len(cells) > 2 and _iso(cells[2]):
            row["fecha_fin"] = _iso(cells[2])
        if len(cells) > 4 and cells[4]:
            row["descripcion"] = cells[4]
        if len(cells) > 5 and cells[5]:
            row["expediente"] = cells[5]
        if len(cells) > 6 and cells[6]:
            row["categoria"] = cells[6]
        if len(links) > 1:
            row["adjuntos"] = [{"url": link} for link in links[1:]]
        rows.setdefault(key, row)
    return list(rows.values())


def _moad_has_more(page: str) -> bool:
    # RichFaces renders a hidden scroller when the result page was not loaded.
    # A hidden/empty tbody is therefore a coverage gap, not evidence of emptiness.
    return bool(re.search(r"rich-datascr[^>]*display:\s*(?!none)", page, re.I))


class NevadaAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the Gestiona board and union it with Nevada's Diputación mirror."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Keep the shared reader as the source of truth for the live Gestiona board.
        main = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        mirror_url = str(self.config.get("mirror_url") or MIRROR_URL)
        try:
            response = requests.get(
                mirror_url,
                timeout=30,
                headers={"User-Agent": USER_AGENT},
            )
            response.raise_for_status()
            mirror_rows = parse_moad_rows(response.text, response.url)
            # The current MOAD response has an empty JSF table body and hides
            # its pager until an Ajax search is submitted. Do not treat this as
            # a confirmed empty board.
            mirror_truncated = not mirror_rows or _moad_has_more(response.text)
        except requests.RequestException:
            mirror_rows = []
            mirror_truncated = True

        web_rows: list[dict[str, Any]] = []
        web_truncated = False
        try:
            web_response = requests.get(
                WEB_ANNOUNCEMENTS_URL, timeout=30, headers={"User-Agent": USER_AGENT}
            )
            web_response.raise_for_status()
            web_rows = parse_web_announcements(web_response.text, web_response.url)
            # Follow every detail page so that descriptions and attachments are
            # retained when the official page exposes them.
            for row in web_rows:
                try:
                    detail = requests.get(row["url"], timeout=30, headers={"User-Agent": USER_AGENT})
                    detail.raise_for_status()
                    detail_soup = BeautifulSoup(detail.text, "html.parser")
                    main_content = detail_soup.select_one("main") or detail_soup.select_one(".contenido")
                    if main_content:
                        description = main_content.get_text(" ", strip=True)
                        if description:
                            row["descripcion"] = description[:5000]
                    attachments = []
                    for anchor in detail_soup.select("a[href]"):
                        target = urljoin(detail.url, anchor["href"])
                        if re.search(r"\.(?:pdf|docx?|xlsx?|odt|ods)(?:$|\?)", target, re.I):
                            attachments.append({"titulo": anchor.get_text(" ", strip=True), "url": target})
                    if attachments:
                        row["adjuntos"] = attachments
                except requests.RequestException:
                    web_truncated = True
            if not web_rows:
                web_truncated = True
        except requests.RequestException:
            web_truncated = True

        for row in main.anuncios:
            row.setdefault("fuente_original", row.get("fuente"))
        by_id = {row["id"]: row for row in main.anuncios}
        for row in [*mirror_rows, *web_rows]:
            row.setdefault("fuente_original", row.get("fuente"))
            by_id.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=main.clicks,
            truncated=main.truncated or mirror_truncated or web_truncated,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public planning inventory"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "Licencias disabled by manifest"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
