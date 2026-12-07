"""Creixell official notices and its published POUM advance inventory."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://creixell.eadministracio.cat/board/"
PUBLICATIONS_URL = "https://www.creixell.cat/ajuntament/anuncis-i-publicacions"
PLANNING_URL = "https://www.creixell.cat/arees/urbanisme/anuncis-oficials-avanc-del-poum"
PLANNING_DOCS_URL = "https://www.creixell.cat/arees/urbanisme/informacio-publica-avanc-del-poum"
SITE_HOST = "www.creixell.cat"
MAX_ARCHIVE_PAGES = 40
USER_AGENT = "homes-municipio-creixell/1.0"


def _stable_id(source: str, url: str) -> str:
    return "creixell-" + source + "-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:20]


def _date(value: str) -> str | None:
    value = " ".join(value.split())
    iso = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})\b", value)
    if iso:
        try:
            return date(int(iso[1]), int(iso[2]), int(iso[3])).isoformat()
        except ValueError:
            return None
    dmy = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", value)
    if dmy:
        try:
            return date(int(dmy[3]), int(dmy[2]), int(dmy[1])).isoformat()
        except ValueError:
            return None
    return None


def parse_publications(page: str, page_url: str = PUBLICATIONS_URL) -> tuple[list[dict[str, Any]], str | None]:
    """Parse all archive cards and an exposed next-page link, without topic filters."""
    soup = BeautifulSoup(page, "html.parser")
    core = soup.select_one("#content-core") or soup
    records: dict[str, dict[str, Any]] = {}
    cards = core.select(".item")
    for card in cards:
        heading = card.select_one("h2, h3, .tileHeadline")
        if heading is None:
            continue
        title_link = heading.select_one("a[href]")
        title = heading.get_text(" ", strip=True)
        source_url = urljoin(page_url, title_link.get("href")) if title_link else page_url
        if urlparse(source_url).hostname != SITE_HOST:
            continue
        attachments = []
        for link in card.select("a[href]"):
            href = urljoin(page_url, link.get("href", ""))
            if urlparse(href).hostname != SITE_HOST or href == source_url:
                continue
            if href not in attachments:
                attachments.append(href)
        description = " ".join(
            text.strip() for text in card.stripped_strings
            if text.strip() and text.strip() != title
        )
        date_text = " ".join(
            [tag.get("datetime", "") for tag in card.select("time[datetime]")]
            + [card.get_text(" ", strip=True)]
        )
        item = {
            "id": _stable_id("web", source_url), "fuente": "creixell_web",
            "url": source_url, "titulo": title, "descripcion": description,
            "adjuntos": attachments,
        }
        published = _date(date_text)
        if published:
            item["fecha_publicacion"] = published
        records.setdefault(item["id"], item)

    next_link = soup.select_one('a[rel="next"][href], .listingBar a.next[href], a.next[href]')
    next_url = urljoin(page_url, next_link["href"]) if next_link else None
    if next_url and urlparse(next_url).hostname != SITE_HOST:
        next_url = None
    return list(records.values()), next_url


def parse_planning(html: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Represent the current official POUM advance and its official publication files."""
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    if "Avanç del POUM" not in text and "Avanç de POUM" not in text:
        raise ValueError("Creixell POUM official notice page no longer identifies the POUM advance")
    official_docs = []
    for link in soup.select("a[href]"):
        href = urljoin(page_url, link["href"])
        if urlparse(href).hostname == SITE_HOST and href.lower().endswith(".pdf"):
            official_docs.append({"titulo": link.get_text(" ", strip=True), "url": href})
    if not official_docs:
        raise ValueError("Creixell POUM page exposes no official publication files")
    return [{
        "id": _stable_id("poum", page_url), "municipio": "Creixell",
        "codigo_ine": "43050", "titulo": "Avanç del Pla d'Ordenació Urbanística Municipal (POUM) de Creixell",
        "tipo": "Avanç del POUM", "fase": "informació pública finalitzada",
        "fecha": None, "fecha_publicacion": None, "url": page_url,
        "url_documentos": PLANNING_DOCS_URL, "documentos_oficiales": official_docs,
        "source": "ayuntamiento", "origen": "planejament_municipal",
        "descripcion": "Documentació municipal de l'avanç del POUM i anuncis oficials de publicació.",
        "lat": None, "lon": None, "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se publica geometría de expedientes en las fuentes consultadas",
    }]


class CreixellAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.creixell.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union of the Gestiona board and the municipal public-announcements archive."""
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})
        rows = list(board.anuncios)
        seen_ids = {row["id"] for row in rows}
        visited: set[str] = set()
        current: str | None = PUBLICATIONS_URL
        truncated = board.truncated
        while current:
            if current in visited or len(visited) >= MAX_ARCHIVE_PAGES:
                truncated = True
                break
            visited.add(current)
            try:
                response = session.get(current, timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                break
            if urlparse(response.url).hostname != SITE_HOST:
                truncated = True
                break
            page_rows, next_url = parse_publications(response.text, response.url)
            for row in page_rows:
                if row["id"] not in seen_ids:
                    rows.append(row)
                    seen_ids.add(row["id"])
            current = next_url
        return BoardResult(board_url=board_url, anuncios=rows,
                           clicks=board.clicks + max(0, len(visited) - 1), truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(PLANNING_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != SITE_HOST:
            raise ValueError("Unexpected Creixell planning redirect")
        rows = parse_planning(response.text, response.url)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public register of granted licences"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
