"""Adapter shell for Argés; announcements use the shared Gestiona reader."""

from __future__ import annotations

import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class _AttachmentParser(HTMLParser):
    """Collect file preview URLs embedded in a Gestiona notice page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.urls: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        for attr in ("src", "data", "href"):
            value = values.get(attr)
            if value and "/preview/pdf/" in value:
                self.urls.append(value)


def attachment_urls(preview_html: str, preview_url: str) -> list[str]:
    parser = _AttachmentParser()
    parser.feed(preview_html)
    return list(dict.fromkeys(urljoin(preview_url, value) for value in parser.urls))


class ArgesAyuntamientoAdapter(AyuntamientoAdapter):
    """Use the shared Gestiona reader and add links to exposed PDF copies."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        result = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        session = requests.Session()
        session.headers["User-Agent"] = str(
            self.config.get("user_agent") or "homes-municipio-arges/1.0"
        )
        for row in result.anuncios:
            try:
                response = session.get(row["url"], timeout=30)
                response.raise_for_status()
            except requests.RequestException:
                result.truncated = True
                continue
            attachments = attachment_urls(response.text, row["url"])
            if attachments:
                row["adjuntos"] = [{"url": url} for url in attachments]
        return result

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"rows": 0, "status": "ok"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
