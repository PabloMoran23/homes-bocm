"""Public municipal notices and planning document inventory for Víznar."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ANNOUNCEMENTS_URL = "https://viznar.es/participacion/anuncios/"
BOARD_URL = "https://moad.dipgra.es/moad/Gtablon_web-moad/index.htm?codOrganismo=PT189"
PLANNING_URL = "https://viznar.es/ayuntamiento/plan-de-ordenacion-urbana/"
USER_AGENT = "homes-municipio-viznar/1.0"
MAX_LIST_PAGES = 30
MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5,
    "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
    "octubre": 10, "noviembre": 11, "diciembre": 12,
}
DATE_RE = re.compile(r"\b(\d{1,2})\s+(?:de\s+)?(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+(?:de\s+)?(\d{4})\b", re.I)


def _stable_id(source: str, document: str) -> str:
    return "viznar-" + hashlib.sha256(f"{source}|{document}".encode("utf-8")).hexdigest()[:24]


def parse_iso_date(value: str) -> str | None:
    match = DATE_RE.search(" ".join(value.split()))
    if not match:
        return None
    day, month, year = match.groups()
    try:
        return date(int(year), MONTHS[month.lower()], int(day)).isoformat()
    except ValueError:
        return None


def parse_notice_listing(html: str, page_url: str) -> tuple[list[dict], str | None]:
    """Return notice cards and an explicitly linked next page, if present."""
    soup = BeautifulSoup(html, "html.parser")
    records: list[dict] = []
    for listing in soup.select(".SagaListado"):
        header = listing.select_one(".cabecera .titulo")
        if not header or header.get_text(" ", strip=True).casefold() != "anuncios":
            continue
        for item in listing.select("li.elementoListado"):
            title_node = item.select_one("h3.titulo_elemento")
            link = (title_node.find("a", href=True) if title_node else None) or item.select_one("a[href]")
            if not title_node or not link:
                continue
            title = title_node.get_text(" ", strip=True)
            detail_url = urljoin(page_url, link["href"])
            date_text = " ".join(item.stripped_strings)
            records.append({
                "titulo": title,
                "url": detail_url,
                "fecha_publicacion": parse_iso_date(date_text),
                "categoria": "Anuncios",
                "fuente_url": page_url,
            })
    next_link = soup.select_one('a[rel="next"][href], a.siguiente[href], .paginacion a[aria-label*="iguiente"][href]')
    return records, urljoin(page_url, next_link["href"]) if next_link else None


def parse_notice_detail(html: str, detail_url: str, notice: dict) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".formatter.ContenidoSAGA") or soup.select_one("#contenido") or soup
    date_node = content.select_one(".metaFormatter .fecha, time[datetime]")
    published = (date_node.get("datetime")[:10] if date_node and date_node.get("datetime")
                 else parse_iso_date(date_node.get_text(" ", strip=True)) if date_node
                 else notice.get("fecha_publicacion"))
    description_node = content.select_one(".contenidoFormatter")
    description = " ".join(description_node.stripped_strings) if description_node else " ".join(content.stripped_strings)
    pdf = next((urljoin(detail_url, a["href"]) for a in content.select('a[href]')
                if a.get_text(" ", strip=True).casefold().endswith("pdf") or ".pdf" in a["href"].casefold()), None)
    identity = detail_url
    return {
        "id": _stable_id("viznar-anuncios", identity),
        "fuente": "viznar_anuncios",
        "fuente_url": notice.get("fuente_url", ANNOUNCEMENTS_URL),
        "url": detail_url,
        "titulo": notice["titulo"],
        "fecha_publicacion": published,
        "categoria": "Anuncios",
        "descripcion": description,
        "adjuntos": [pdf] if pdf else [],
    }


def parse_planning_inventory(html: str, source_url: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict] = {}
    for anchor in soup.select("a[href]"):
        title = " ".join(anchor.get_text(" ", strip=True).split())
        target = urljoin(source_url, anchor["href"])
        if not title or urlparse(target).scheme not in {"http", "https"}:
            continue
        if "PGOU" not in title.upper() and "PLAN" not in title.upper() and not target.lower().endswith(".pdf"):
            continue
        key = _stable_id("viznar-planeamiento", target)
        records.setdefault(key, {
            "id": key, "municipio": "Víznar", "codigo_ine": "18189", "provincia": "Granada",
            "titulo": title, "tipo": "documento de planeamiento urbanístico", "url": target,
            "fuente_url": source_url, "source": "ayuntamiento", "origen": "inventario_planeamiento",
            "publication_ready": False, "geometry_status": "unavailable",
        })
    return list(records.values())


class ViznarAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})
        self.announcements_url = str(self.config.get("announcements_url") or ANNOUNCEMENTS_URL)
        self.planning_url = str(self.config.get("planning_url") or PLANNING_URL)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read all pages and detail pages in the official municipal Anuncios list.

        The manifest also records the official Diputación G·TABLÓN mirror. Its
        JSF interface currently returns no server-rendered rows, so this source
        limitation is explicitly reflected as truncated.
        """
        page_url = self.announcements_url
        seen_pages: set[str] = set()
        notices: dict[str, dict] = {}
        truncated = False
        pages = 0
        while page_url and pages < MAX_LIST_PAGES:
            canonical = page_url.split("#", 1)[0]
            if canonical in seen_pages:
                truncated = True
                break
            seen_pages.add(canonical)
            try:
                response = self.session.get(canonical, timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                break
            if urlparse(response.url).hostname not in {"viznar.es", "www.viznar.es"}:
                truncated = True
                break
            cards, next_url = parse_notice_listing(response.text, response.url)
            pages += 1
            if not cards:
                # The official feed may be genuinely empty, but a page that no
                # longer resembles the expected listing is a failed source.
                soup = BeautifulSoup(response.text, "html.parser")
                if not soup.select_one(".SagaListado"):
                    truncated = True
            for card in cards:
                notices.setdefault(card["url"], card)
            page_url = next_url
        if page_url:
            truncated = True

        rows: dict[str, dict] = {}
        for notice in notices.values():
            try:
                response = self.session.get(notice["url"], timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname not in {"viznar.es", "www.viznar.es"}:
                    truncated = True
                    continue
                row = parse_notice_detail(response.text, response.url, notice)
                rows.setdefault(row["id"], row)
            except requests.RequestException:
                truncated = True

        # Check the dedicated official mirror on each capture. It is a JSF
        # application; the current public response exposes no announcement
        # records to this read-only HTML client, so historical coverage stays
        # explicitly incomplete.
        if board_url:
            try:
                board_response = self.session.get(board_url, timeout=30)
                board_response.raise_for_status()
                if urlparse(board_response.url).hostname != "moad.dipgra.es":
                    truncated = True
                else:
                    board_soup = BeautifulSoup(board_response.text, "html.parser")
                    table = board_soup.select_one("#idBandejaAnuncios")
                    visible_records = table.select("tr") if table else []
                    has_rows = any(len(row.select("td")) > 1 for row in visible_records)
                    if has_rows:
                        # The JSF table has no stable public row schema unless
                        # its client-side query is completed; do not claim full
                        # capture from a partially rendered board.
                        truncated = True
                    else:
                        truncated = True
            except requests.RequestException:
                truncated = True
        return BoardResult(board_url=board_url or self.announcements_url,
                           anuncios=list(rows.values()), clicks=max(0, pages - 1), truncated=truncated)

    def _write_projects(self, out_jsonl: Path) -> dict:
        response = self.session.get(self.planning_url, timeout=30)
        response.raise_for_status()
        if urlparse(response.url).hostname not in {"viznar.es", "www.viznar.es"}:
            raise ValueError("Unexpected planning inventory redirect")
        rows = parse_planning_inventory(response.text, response.url)
        out = Path(out_jsonl)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False,
                "coverage": "current_document_inventory"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._write_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        out = Path(out_jsonl)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
