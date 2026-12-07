"""Public notice board reader for As Pontes de García Rodríguez."""
from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.aspontes.org/sxc/es/informacion/tablon/index.html"
_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b")
_EXPEDIENTE = re.compile(r"\b(?:EXP|EXPEDIENTE)\s*[:.]\s*([A-Z0-9][A-Z0-9/._-]+)", re.I)


def _iso_date(value: str | None) -> str | None:
    match = _DATE.search(value or "")
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    if year < 100:
        year += 2000 if year < 70 else 1900
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_index(html: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Return board cards and every official pagination URL exposed by a page."""
    soup = BeautifulSoup(html, "html.parser")
    notices: list[dict[str, Any]] = []
    for card in soup.select(".noticia"):
        link = card.select_one("h3 a[href]")
        if not link:
            continue
        detail_url = urljoin(page_url, link["href"])
        if urlparse(detail_url).hostname != "sede.aspontes.org":
            continue
        paragraphs = [" ".join(p.stripped_strings) for p in card.select("p")]
        if not paragraphs:
            continue
        title = paragraphs[1] if len(paragraphs) > 1 and _iso_date(paragraphs[0]) else paragraphs[0]
        date_text = paragraphs[0] if _iso_date(paragraphs[0]) else None
        if len(paragraphs) > 1 and title == paragraphs[0]:
            date_text = next((p for p in paragraphs if _iso_date(p)), None)
        source_id = urlparse(detail_url).path.rsplit("/", 1)[-1]
        notices.append({
            "id": "as-pontes-" + hashlib.sha256(source_id.encode("utf-8")).hexdigest()[:20],
            "fuente": "sede_as_pontes",
            "documento_id": source_id,
            "url": detail_url,
            "categoria": " ".join(link.stripped_strings),
            "titulo": title,
            "fecha_publicacion": _iso_date(date_text),
        })
    pages = []
    for link in soup.select('a[href*="page="]'):
        url = urljoin(page_url, link["href"])
        if not urlparse(page_url).query and url.endswith("?page=1"):
            continue  # the unparameterized index is page 1
        if urlparse(url).hostname == "sede.aspontes.org" and url not in pages:
            pages.append(url)
    return notices, pages


def enrich_detail(record: dict[str, Any], html: str, detail_url: str) -> dict[str, Any]:
    """Add detail fields explicitly published by the municipal notice page."""
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".col-md-9") or soup
    heading = content.select_one("h2")
    if heading:
        record["categoria"] = " ".join(heading.stripped_strings)
    text_parts = [" ".join(p.stripped_strings) for p in content.select("p")]
    text_parts = [part for part in text_parts if part]
    if text_parts:
        # The first paragraph is the card title. Keep additional source prose.
        if not record.get("titulo"):
            record["titulo"] = text_parts[0]
        descriptions = [part for part in text_parts if part != record.get("titulo") and not _iso_date(part)]
        if descriptions:
            record["descripcion"] = "\n".join(descriptions)
        for part in text_parts:
            match = _EXPEDIENTE.search(part)
            if match:
                record["expediente"] = match.group(1).rstrip(".,;")
                break
    attachments = []
    for link in content.select("a[href]"):
        href = urljoin(detail_url, link["href"])
        if "/resources/" in href or "/recursos/downloads/" in href:
            attachments.append({"titulo": " ".join(link.stripped_strings), "url": href})
    if attachments:
        record["adjuntos"] = attachments
    return record


class AsPontesAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipality's own board hosted by Diputación de A Coruña."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://concello.aspontes.org")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "homes-municipio-as-pontes/1.0"})

    def read_anuncios(self, board_url: str) -> BoardResult:
        first_url = board_url or BOARD_URL
        queue = [first_url]
        seen_pages: set[str] = set()
        records: dict[str, dict[str, Any]] = {}
        truncated = False
        pages_fetched = 0
        if "page=" not in first_url:
            seen_pages.add(first_url + "?page=1")
        while queue:
            page_url = queue.pop(0)
            if page_url in seen_pages:
                truncated = True
                continue
            seen_pages.add(page_url)
            try:
                response = self.session.get(page_url, timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                truncated = True
                break
            pages_fetched += 1
            page_rows, exposed_pages = parse_index(response.text, page_url)
            if not page_rows:
                # The board landing page is a shell that links to its full index.
                if page_url.rstrip("/").endswith("informacion"):
                    queue.append(BOARD_URL)
                    continue
                truncated = True
                continue
            for record in page_rows:
                records.setdefault(record["id"], record)
            for exposed in exposed_pages:
                if exposed not in seen_pages and exposed not in queue:
                    queue.append(exposed)
        for record in records.values():
            try:
                response = self.session.get(record["url"], timeout=30)
                response.raise_for_status()
                enrich_detail(record, response.text, record["url"])
            except requests.RequestException:
                truncated = True
        return BoardResult(first_url, list(records.values()), max(0, pages_fetched - 1), truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "Licencias no incluidas en la captura de anuncios")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No hay un feed municipal fiable de proyectos urbanísticos")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
