"""Roales (Zamora): municipal adapter and shared Gestiona notice reader."""
from __future__ import annotations

from pathlib import Path
from typing import Any
from html.parser import HTMLParser
import re
import urllib.request
from urllib.parse import urljoin, urlparse

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board
from municipio.http import fetch_text


class _DocumentLinks(HTMLParser):
    """Extract the public copy link exposed by a Gestiona document page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._href: str | None = None
        self._text: list[str] = []
        self.downloads: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data: str) -> None:
        if self._href:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href:
            if "descargar una copia" in " ".join(self._text).lower():
                self.downloads.append(self._href)
            self._href = None
            self._text = []


def _preview_metadata(page: str, preview_url: str) -> tuple[list[dict[str, str]], str | None]:
    parser = _DocumentLinks()
    parser.feed(page)
    host = urlparse(preview_url).hostname
    attachments = []
    for href in parser.downloads:
        target = urljoin(preview_url, href)
        if urlparse(target).hostname != host:
            continue
        attachments.append({"url": target, "titulo": "Descargar una copia"})
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))
    match = re.search(r"Fecha de creación\s*(\d{1,2})-([a-záéíóú]+)-(\d{4})", text, re.I)
    months = {name: number for number, name in enumerate(
        "ene feb mar abr may jun jul ago sep oct nov dic".split(), 1
    )}
    created = None
    if match:
        month = months.get(match.group(2).lower()[:3])
        if month:
            try:
                from datetime import date

                created = date(int(match.group(3)), month, int(match.group(1))).isoformat()
            except ValueError:
                pass
    return attachments, created


class RoalesAyuntamientoAdapter(AyuntamientoAdapter):
    """Use the official Gestiona board and leave planning/licences disabled."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        result = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        # Gestiona exposes the document copy on the linked preview page. Keep
        # the board URL as the notice source and retain the separate PDF URL.
        for notice in result.anuncios:
            preview = str(notice.get("url") or "")
            if urlparse(preview).hostname != urlparse(board_url).hostname:
                result.truncated = True
                continue
            try:
                page = fetch_text(urllib.request.Request(
                    preview, headers={"User-Agent": "homes-municipio-roales/1.0"},
                ), timeout=30)
                attachments, created = _preview_metadata(page, preview)
                if attachments:
                    notice["adjuntos"] = attachments
                if created:
                    notice["fecha_creacion_documento"] = created
            except Exception:  # noqa: BLE001 - retain notice, flag incomplete evidence
                result.truncated = True
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
