"""Pedro Martínez notice capture: shared Gestiona board plus the official web archive."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://pedromartinez.es/participacion/anuncios/"
BOARD_URL = "https://pedromartinez.sedelectronica.es/board/"
USER_AGENT = "homes-municipio-pedro-martinez/1.0"


def _iso_date(value: str) -> str | None:
    value = " ".join(value.split())
    m = re.search(r"(?<!\d)(\d{1,2})\s+(?:de\s+)?([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)\s+(?:de\s+)?(\d{4})(?!\d)", value)
    if m:
        months = {name: n for n, names in enumerate(("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"), 1) for name in (names,)}
        month = months.get(m.group(2).lower())
        if month:
            try:
                return date(int(m.group(3)), month, int(m.group(1))).isoformat()
            except ValueError:
                return None
    m = re.search(r"(?<!\d)(\d{1,2})[./-](\d{1,2})[./-](\d{4})(?!\d)", value)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            return None
    return None


def parse_archive_page(source_url: str, page_html: str) -> tuple[list[dict[str, Any]], str | None]:
    """Parse all archive items on one page and the explicit next-page link, if any."""
    soup = BeautifulSoup(page_html, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for link in soup.select('a[href]'):
        if link.get_text(" ", strip=True).lower() != "ir al detalle":
            continue
        detail_url = urljoin(source_url, link["href"])
        parsed = urlparse(detail_url)
        if parsed.hostname not in {"pedromartinez.es", "www.pedromartinez.es"} or not parsed.path.startswith("/participacion/anuncios/"):
            continue
        block = link.find_parent("li") or link.parent
        title_node = block.select_one(".titulo_elemento, h1, h2, h3, h4, .titulo, .title")
        title = title_node.get_text(" ", strip=True) if title_node else ""
        if not title:
            title = link.find_parent().get_text(" ", strip=True).replace("Ir al detalle", "").strip()
        if not title:
            continue
        date_node = block.select_one(".fecha_elemento, .fecha, time, .date")
        date_text = (date_node.get("datetime") or date_node.get_text(" ", strip=True)) if date_node else ""
        published = _iso_date(date_text)
        key = "pedromartinez-web-" + hashlib.sha256(detail_url.split("?", 1)[0].encode()).hexdigest()[:20]
        rows.setdefault(key, {
            "id": key, "fuente": "web_municipal", "url": detail_url.split("?", 1)[0],
            "url_fuente": source_url, "titulo": title, "fecha_publicacion": published,
            "fecha_fin": None,
        })
    next_url = None
    for a in soup.select('a[rel="next"], .pagination a, .nav-links a, a.next, a[aria-label*=iguiente]'):
        label = " ".join(a.get_text(" ", strip=True).lower().split())
        if a.get("rel") == ["next"] or "next" in a.get("class", []) or "siguiente" in label or "older" in label or label in {"›", "»"}:
            target = urljoin(source_url, a.get("href", ""))
            if urlparse(target).hostname in {"pedromartinez.es", "www.pedromartinez.es"}:
                next_url = target
                break
    return list(rows.values()), next_url


def parse_archive_detail(detail_url: str, page_html: str, listing_row: dict[str, Any]) -> dict[str, Any]:
    soup = BeautifulSoup(page_html, "html.parser")
    main = soup.select_one("main, article, .contenido, .content") or soup
    description = " ".join(main.get_text(" ", strip=True).split())
    attachments: dict[str, dict[str, str]] = {}
    for a in main.select("a[href]"):
        target = urljoin(detail_url, unescape(a["href"]))
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname not in {"pedromartinez.es", "www.pedromartinez.es", "bop.dipgra.es"}:
            continue
        label = a.get_text(" ", strip=True)
        if any(ext in parsed.path.lower() for ext in (".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx")) or "/pdflink/" in parsed.path:
            attachments.setdefault(target, {"titulo": label, "url": target})
    title_node = main.select_one(".tituloCabecera, .titulo_cabecera, h1")
    if title_node and title_node.get_text(" ", strip=True).lower() not in {"anuncios", "ayuntamiento de pedro martínez"}:
        listing_row["titulo"] = title_node.get_text(" ", strip=True)
    # Keep only prose outside common navigation/footer blocks as the source description.
    content = main.select_one(".contenido, .entry-content, .contenido-texto, .content-text, .descripcion")
    if content:
        description = " ".join(content.get_text(" ", strip=True).split())
    listing_row["descripcion"] = description or None
    listing_row["adjuntos"] = list(attachments.values())
    return listing_row


@dataclass
class _Response:
    text: str
    url: str


class PedroMartinezAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://pedromartinez.es")

    def _fetch(self, url: str) -> _Response:
        response = requests.get(url, timeout=35, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        response.raise_for_status()
        if urlparse(response.url).hostname not in {"pedromartinez.es", "www.pedromartinez.es", "pedromartinez.sedelectronica.es"}:
            raise ValueError(f"Unexpected source redirect: {response.url}")
        return _Response(response.text, response.url)

    def _save_evidence(self, name: str, content: str) -> None:
        directory = self.config.get("evidence_dir")
        if directory:
            path = Path(directory)
            path.mkdir(parents=True, exist_ok=True)
            (path / name).write_text(content, encoding="utf-8")

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        all_rows: dict[str, dict[str, Any]] = {row["id"]: row for row in board.anuncios}
        truncated = board.truncated
        visited: set[str] = set()
        page_url: str | None = ARCHIVE_URL
        page_no = 0
        while page_url:
            if page_url in visited:
                truncated = True
                break
            visited.add(page_url)
            page_no += 1
            try:
                response = self._fetch(page_url)
                self._save_evidence(f"pedromartinez_archive_page_{page_no}.html", response.text)
                rows, next_url = parse_archive_page(response.url, response.text)
                for index, row in enumerate(rows, 1):
                    existing = list(all_rows.values())
                    if row["url"] in {rec.get("url") for rec in existing} or any(
                        " ".join(str(rec.get("titulo") or "").casefold().split())
                        == " ".join(str(row.get("titulo") or "").casefold().split())
                        and rec.get("fecha_publicacion") == row.get("fecha_publicacion")
                        for rec in existing
                    ):
                        continue
                    try:
                        detail = self._fetch(row["url"])
                        self._save_evidence(f"pedromartinez_archive_detail_{page_no}_{index}.html", detail.text)
                        rec = parse_archive_detail(detail.url, detail.text, row)
                    except Exception:
                        # The listing still provides a valid notice record; keep it
                        # and advertise that its detail page could not be enriched.
                        rec = row
                        truncated = True
                    all_rows.setdefault(rec["id"], rec)
                page_url = next_url
            except Exception:
                truncated = True
                break
        return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=board.clicks + max(0, page_no - 1), truncated=truncated)

    # Planning feed: the official site exposes this dedicated current notices archive,
    # but no verified planning register. Keep the standard project output disabled.
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No reliable municipal planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No public licence register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
