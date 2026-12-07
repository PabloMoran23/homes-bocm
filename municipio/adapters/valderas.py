"""Valderas uses the shared Gestiona reader for its complete public notice board."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://www.aytovalderas.es/ayuntamiento/tablon-de-anuncios/indexOld.html"
ARCHIVE_HOST = "www.aytovalderas.es"
ARCHIVE_PREFIX = "/_contenidos/tablon-de-anuncios/"
ATTACHMENT_SUFFIXES = {".pdf", ".doc", ".docx", ".odt", ".xls", ".xlsx", ".jpg", ".jpeg", ".png", ".zip"}


class ValderasAyuntamientoAdapter(AyuntamientoAdapter):
    """No separate project or licence inventory has been verified for Valderas."""

    @staticmethod
    def parse_archive_page(page: str, page_url: str) -> tuple[list[dict[str, Any]], str | None]:
        soup = BeautifulSoup(page, "html.parser")
        records: dict[str, dict[str, Any]] = {}
        for link in soup.select("a[href]"):
            target = urljoin(page_url, link["href"])
            parsed = urlparse(target)
            if parsed.hostname != ARCHIVE_HOST or not parsed.path.startswith(ARCHIVE_PREFIX):
                continue
            title = link.get_text(" ", strip=True)
            if not title:
                continue
            canonical = target.split("#", 1)[0]
            records.setdefault(canonical, {
                "id": "valderas-archive-" + hashlib.sha256(canonical.encode()).hexdigest()[:20],
                "fuente": "archivo_municipal_web",
                "sede": ARCHIVE_HOST,
                "documento_id": None,
                "url": canonical,
                "titulo": title,
            })
        next_page = None
        for link in soup.select("a[href]"):
            label = link.get_text(" ", strip=True).lower()
            if label in {"siguiente »", "siguiente", "next"}:
                next_page = urljoin(page_url, link["href"])
                break
        return list(records.values()), next_page

    @staticmethod
    def parse_archive_detail(page: str, page_url: str) -> list[dict[str, str]]:
        soup = BeautifulSoup(page, "html.parser")
        attachments = {}
        for link in soup.select("a[href]"):
            target = urljoin(page_url, link["href"])
            parsed = urlparse(target)
            suffix = Path(parsed.path).suffix.lower()
            if parsed.hostname == ARCHIVE_HOST and suffix in ATTACHMENT_SUFFIXES:
                attachments.setdefault(target, {"titulo": link.get_text(" ", strip=True), "url": target})
        return list(attachments.values())

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        records = {row["id"]: row for row in board.anuncios}
        visited: set[str] = set()
        page_url: str | None = ARCHIVE_URL
        truncated = board.truncated
        while page_url:
            if page_url in visited or len(visited) >= 100:
                truncated = True
                break
            visited.add(page_url)
            try:
                response = requests.get(page_url, timeout=30, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
                response.raise_for_status()
                if urlparse(response.url).hostname != ARCHIVE_HOST:
                    raise ValueError("archive redirected outside the official municipal host")
                rows, next_page = self.parse_archive_page(response.text, response.url)
                if not rows:
                    raise ValueError("archive page exposed no notice links")
                for row in rows:
                    detail = requests.get(row["url"], timeout=30, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
                    detail.raise_for_status()
                    if urlparse(detail.url).hostname != ARCHIVE_HOST:
                        raise ValueError("archive notice redirected outside the official municipal host")
                    row["adjuntos"] = self.parse_archive_detail(detail.text, detail.url)
                    records.setdefault(row["id"], row)
                if next_page and urlparse(next_page).hostname != ARCHIVE_HOST:
                    raise ValueError("archive pagination left the official municipal host")
                page_url = next_page
            except Exception:
                truncated = True
                break
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=board.clicks + max(0, len(visited) - 1), truncated=truncated)

    @staticmethod
    def _empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
