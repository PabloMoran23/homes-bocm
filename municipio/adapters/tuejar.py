"""Tuéjar municipal portal adapter.

Public notices are collected from the official Gestiona board by the shared
reader. Project and licence feeds are disabled until a complete public source is
verified.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board
from municipio.http import fetch_text

_PDF_FRAME = re.compile(r'<iframe\b[^>]*\bsrc=["\']([^"\']+)["\']', re.I)


class TuejarAyuntamientoAdapter(AyuntamientoAdapter):
    """Reader for the official Tuéjar electronic notice board."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        result = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        # Gestiona exposes the attached PDF in each public preview page. Keep
        # both that page (the shared reader's ``url``) and the direct PDF URL.
        for notice in result.anuncios:
            try:
                detail_url = str(notice["url"])
                page = fetch_text(Request(detail_url, headers={"User-Agent": "homes-municipio-tuejar/1.0"}), timeout=30)
                attachments = []
                for match in _PDF_FRAME.finditer(page):
                    target = urljoin(detail_url, match.group(1))
                    parsed = urlparse(target)
                    if parsed.scheme in {"http", "https"} and parsed.netloc == urlparse(board_url).netloc:
                        attachments.append(target)
                if attachments:
                    notice["adjuntos"] = list(dict.fromkeys(attachments))
            except Exception:  # noqa: BLE001 - notice remains captured, but detail coverage is partial
                result.truncated = True
        return result

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
