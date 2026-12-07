"""Adapter for Atzeneta del Maestrat's public notice sources."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BANDOS_URL = "https://www.atzenetadelmaestrat.es/es/bandos"
BANDOS_PREFIX = "/es/bandos/"
USER_AGENT = "homes-municipio-atzeneta-del-maestrat/1.0"


def parse_bandos(list_html: str, list_url: str = BANDOS_URL, fetch=None) -> tuple[list[dict[str, Any]], int, bool]:
    """Read every linked notice in the municipal Bandos listing and its pages."""
    listing = BeautifulSoup(list_html, "html.parser")
    links: dict[str, str] = {}
    for anchor in listing.select(f'a[href^="{BANDOS_PREFIX}"]'):
        href = urljoin(list_url, anchor.get("href", ""))
        path = urlparse(href).path
        if path.startswith(BANDOS_PREFIX) and path.rstrip("/") != BANDOS_PREFIX.rstrip("/"):
            links.setdefault(href, anchor.get_text(" ", strip=True))
    # A missing listing container is an error/gap; a genuinely empty list is valid only
    # when the page itself explicitly reports no results.
    if not links and not re.search(r"sin resultados|no hay bandos|no se encontraron", listing.get_text(" ", strip=True), re.I):
        raise ValueError(f"Bandos listing exposes no notice links: {list_url}")
    records: list[dict[str, Any]] = []
    pages = 1
    truncated = False
    for article_url, link_title in links.items():
        try:
            if fetch is None:
                response = requests.get(article_url, timeout=30, headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                article_html = response.text
                final_url = response.url
            else:
                article_html = fetch(article_url)
                final_url = article_url
            pages += 1
        except Exception:
            truncated = True
            continue
        soup = BeautifulSoup(article_html, "html.parser")
        title_node = soup.select_one("h1")
        title = title_node.get_text(" ", strip=True) if title_node else link_title
        if not title:
            truncated = True
            continue
        content = soup.select_one(".field--name-body, article .node__content, article") or soup
        description = content.get_text(" ", strip=True)
        attachments = []
        for a in content.select("a[href]"):
            href = urljoin(final_url, a["href"])
            if urlparse(href).path.lower().endswith((".pdf", ".doc", ".docx", ".odt")):
                attachments.append({"titulo": a.get_text(" ", strip=True), "url": href})
        explicit_date = None
        for candidate in soup.select("time[datetime], meta[property='article:published_time'], meta[name='date']"):
            value = candidate.get("datetime") or candidate.get("content")
            if value:
                try:
                    explicit_date = date.fromisoformat(value[:10]).isoformat()
                    break
                except ValueError:
                    pass
        stable = "atzeneta-bando-" + hashlib.sha256(final_url.encode("utf-8")).hexdigest()[:20]
        records.append({
            "id": stable, "fuente": "web_municipal_bandos", "url": final_url,
            "titulo": title, "descripcion": description,
            "fecha_publicacion": explicit_date, "adjuntos": attachments,
        })
    return records, pages, truncated


class AtzenetaDelMaestratAdapter(AyuntamientoAdapter):
    """Combine the shared Gestiona reader and the municipal Bandos archive."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.atzenetadelmaestrat.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        try:
            response = requests.get(BANDOS_URL, timeout=30, headers={"User-Agent": USER_AGENT})
            response.raise_for_status()
            bandos, pages, truncated = parse_bandos(response.text, response.url)
        except Exception:
            bandos, pages, truncated = [], 0, True
        by_id = {row["id"]: row for row in board.anuncios}
        by_id.update({row["id"]: row for row in bandos})
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()),
                           clicks=board.clicks + pages, truncated=board.truncated or truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un inventario municipal vivo de planeamiento/proyectos."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
