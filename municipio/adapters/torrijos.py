"""Read the public municipal notice board published by Torrijos eAdmin."""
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
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://torrijos.toledo.gob.es/eAdmin/Tablon.do?action=inicioTablon"
BASE_URL = "https://torrijos.toledo.gob.es/eAdmin/"
_DETAIL = re.compile(r"Tablon\.do\?action=verAnuncio&id=([A-Za-z0-9_-]+)")
_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_FILE_CODE = re.compile(r"abrir(?:Original)?\(['\"]([^'\"]+)['\"]\)")


def _iso(value: str | None) -> str | None:
    match = _DMY.search(value or "")
    if not match:
        return None
    try:
        return date(int(match[3]), int(match[2]), int(match[1])).isoformat()
    except ValueError:
        return None


def _clean(text: str) -> str:
    return " ".join(text.split())


def parse_listing_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], list[str]]:
    """Return every notice row on a board page and any explicit next-page links."""
    soup = BeautifulSoup(page, "html.parser")
    notices: dict[str, dict[str, Any]] = {}
    for row in soup.select("tr"):
        anchor = row.select_one('a[href*="Tablon.do?action=verAnuncio&id="]')
        if not anchor:
            continue
        href = urljoin(page_url, anchor.get("href", ""))
        match = _DETAIL.search(href)
        if not match:
            continue
        identifier = match.group(1)
        cells = row.find_all("td", recursive=False)
        if len(cells) < 3:
            continue
        title = _clean(cells[1].get_text(" ", strip=True))
        if not title:
            continue
        period = _clean(cells[2].get_text(" ", strip=True))
        dates = _DMY.findall(period)
        card = row.find_parent(class_=re.compile(r"\bcard\b"))
        category = ""
        if card:
            heading = card.select_one(".card-header")
            category = _clean(heading.get_text(" ", strip=True)) if heading else ""
        detail_url = urljoin(page_url, anchor.get("href", ""))
        notices[identifier] = {
            "id": "torrijos-anuncio-" + identifier.lower(),
            "fuente": "tablón municipal de Torrijos",
            "documento_id": identifier,
            "url": detail_url,
            "titulo": title,
            "categoria": category or None,
            "fecha_publicacion": _iso("/".join(dates[0])) if dates else None,
            "fecha_fin": _iso("/".join(dates[1])) if len(dates) > 1 else None,
        }

    next_pages: list[str] = []
    for anchor in soup.select("a[href]"):
        label = _clean(anchor.get_text(" ", strip=True)).casefold()
        rel = " ".join(anchor.get("rel", [])).casefold()
        if label in {"siguiente", "next", "›", "»", "siguiente página"} or "next" in rel:
            href = anchor.get("href", "")
            if href and not href.startswith("javascript:"):
                next_pages.append(urljoin(page_url, href))
    return list(notices.values()), list(dict.fromkeys(next_pages))


def parse_detail_page(page: str, detail_url: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    fields: dict[str, str] = {}
    for row in soup.select("tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        if len(cells) >= 2:
            key = _clean(cells[0].get_text(" ", strip=True)).rstrip(":")
            value = _clean(cells[1].get_text(" ", strip=True))
            if key and value:
                fields[key.casefold()] = value
    # The eAdmin page uses table and definition-list layouts across versions.
    body = _clean(soup.get_text(" ", strip=True))
    description = fields.get("descripción") or fields.get("descripcion")
    if not description:
        match = re.search(r"Descripción\s+(.+?)\s+Contenido\s+", body, re.I)
        description = _clean(match.group(1)) if match else None
    procedure = fields.get("procedimiento")
    published = _iso(fields.get("fecha inicio publicación") or fields.get("fecha inicio de publicación"))
    end = _iso(fields.get("fecha fin publicación") or fields.get("fecha fin de publicación"))
    attachments: list[dict[str, str]] = []
    for anchor in soup.select('a[href^="javascript:abrir"]'):
        match = _FILE_CODE.search(anchor.get("href", ""))
        if not match:
            continue
        mode = "ori" if "abrirOriginal" in anchor.get("href", "") else "fir"
        link = urljoin(detail_url, "ValidarDocumento.do")
        from urllib.parse import urlencode
        link += "?" + urlencode({"id_Documento": match.group(1), "tipo": "doc", "mode": mode})
        attachments.append({"titulo": _clean(anchor.get("title") or anchor.get_text(" ", strip=True)) or "Documento", "url": link})
    return {
        "expediente": fields.get("identificador"),
        "categoria": fields.get("grupo"),
        "descripcion": description,
        "procedimiento": procedure,
        "fecha_publicacion": published,
        "fecha_fin": end,
        "adjuntos": attachments,
    }


class TorrijosAyuntamientoAdapter(AyuntamientoAdapter):
    """eAdmin board reader. The public listing groups notices by original section."""

    def __init__(self, slug: str, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://torrijos.toledo.gob.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", "homes-municipio-torrijos/1.0")})
        evidence = Path(self.config.get("evidence_dir", "")) if self.config.get("evidence_dir") else None
        if evidence:
            evidence.mkdir(parents=True, exist_ok=True)
            (evidence / "board").mkdir(exist_ok=True)
            (evidence / "details").mkdir(exist_ok=True)

        def get(url: str, name: str) -> str:
            response = session.get(url, timeout=40)
            response.raise_for_status()
            if urlparse(response.url).hostname != urlparse(board_url).hostname:
                raise ValueError(f"Unexpected redirect outside municipal source: {response.url}")
            content = response.content.decode(response.encoding or "ISO-8859-1", errors="replace")
            if evidence:
                (evidence / name).write_text(content, encoding="utf-8")
            return content

        # The landing board also publishes a distinct "VER TODOS" route.
        # It currently returns the same grouped list, but crawl it explicitly
        # so a future all-notices view is not silently omitted.
        all_notices_url = urljoin(board_url, "./Tablon.do?action=verAnuncios")
        pages = list(dict.fromkeys((board_url, all_notices_url)))
        seen_pages: set[str] = set()
        notices: dict[str, dict[str, Any]] = {}
        truncated = False
        while pages:
            url = pages.pop(0)
            if url in seen_pages:
                truncated = True
                continue
            seen_pages.add(url)
            try:
                html = get(url, f"board/page-{len(seen_pages):03d}.html")
            except Exception:
                truncated = True
                continue
            rows, next_pages = parse_listing_page(html, url)
            if not rows and not any(word in _clean(BeautifulSoup(html, "html.parser").get_text(" ", strip=True)).casefold()
                                    for word in ("actualmente, no existen anuncios", "no existen anuncios")):
                truncated = True
            for next_url in next_pages:
                if next_url in seen_pages or next_url in pages:
                    truncated = True
                else:
                    pages.append(next_url)
            for row in rows:
                notices.setdefault(row["id"], row)

        # Detail pages expose the official identifier, exact exposure dates,
        # descriptions and source document validation links.
        for index, row in enumerate(list(notices.values()), 1):
            try:
                detail_html = get(row["url"], f"details/{index:04d}.html")
                detail = parse_detail_page(detail_html, row["url"])
                for key, value in detail.items():
                    if value not in (None, [], ""):
                        if key in {"fecha_publicacion", "fecha_fin", "categoria"} or not row.get(key):
                            row[key] = value
            except Exception:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=max(0, len(seen_pages) - 1), truncated=truncated)

    # This municipality has no verified public grant/licence feed. Keep project
    # capture disabled in the manifest and satisfy the common adapter contract.
    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
