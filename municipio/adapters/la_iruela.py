"""La Iruela official board capture; the current board is Gestiona."""
from __future__ import annotations

import re
import ssl
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from html.parser import HTMLParser

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

LEGACY_BOARD_URL = "https://pst.lairuela.es/"


class _PdfPreview(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.src: str | None = None
        self.title: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "iframe":
            return
        values = dict(attrs)
        src = values.get("src")
        if src and re.search(r"\.pdf(?:\?|$)", src, re.I):
            self.src = src
            self.title = values.get("title")


class LaIruelaAyuntamientoAdapter(AyuntamientoAdapter):
    """Use the shared Gestiona reader and flag the advertised legacy archive gap."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        current = read_board(board_url)
        attachment_gap = False
        for notice in current.anuncios:
            request = urllib.request.Request(
                notice["url"], headers={"User-Agent": "homes-municipio-anuncios/1.0"}
            )
            try:
                with urllib.request.urlopen(request, timeout=15) as response:
                    page = response.read(2_000_001).decode(
                        response.headers.get_content_charset() or "utf-8", "replace"
                    )
                if len(page) > 2_000_000:
                    attachment_gap = True
                    continue
                parsed = _PdfPreview()
                parsed.feed(page)
                if parsed.src:
                    notice["adjuntos"] = [{
                        "titulo": parsed.title or notice.get("titulo") or "Documento PDF",
                        "url": urljoin(notice["url"], parsed.src),
                    }]
            except (OSError, urllib.error.URLError, ssl.SSLError):
                attachment_gap = True

        legacy_inaccessible = False
        request = urllib.request.Request(
            LEGACY_BOARD_URL,
            headers={"User-Agent": "homes-municipio-anuncios/1.0"},
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                # The legacy URL is an advertised archive, not a second current
                # board; a reachable page still needs a reviewed parser.
                legacy_inaccessible = response.status != 200
        except (OSError, urllib.error.URLError, ssl.SSLError):
            legacy_inaccessible = True
        return BoardResult(
            board_url=current.board_url,
            anuncios=current.anuncios,
            clicks=current.clicks,
            truncated=current.truncated or attachment_gap or legacy_inaccessible,
        )

    @staticmethod
    def _write_empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified current municipal planning inventory")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
