"""Adapter for Ribafrecha's official Gestiona notice board."""
from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


def parse_attachments(html: str, page_url: str) -> list[dict[str, str]]:
    """Extract publicly exposed downloadable copies from a notice preview."""
    soup = BeautifulSoup(html, "html.parser")
    found: dict[str, dict[str, str]] = {}
    for link in soup.select("a[href]"):
        title = link.get_text(" ", strip=True)
        if title.lower() not in {"descargar una copia", "descargar copia"}:
            continue
        target = urljoin(page_url, link["href"])
        found.setdefault(target, {"titulo": title, "url": target})
    return list(found.values())


class RibafrechaAyuntamientoAdapter(AyuntamientoAdapter):
    """Use the shared reader and retain public attachment links from previews."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        result = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        truncated = result.truncated
        for notice in result.anuncios:
            try:
                response = requests.get(notice["url"], timeout=30, headers={"User-Agent": "homes-municipio-ribafrecha/1.0"})
                response.raise_for_status()
                notice["adjuntos"] = parse_attachments(response.text, response.url)
            except requests.RequestException:
                # Preserve the board notice, while marking incomplete document metadata.
                truncated = True
        result.truncated = truncated
        return result

    @staticmethod
    def _disabled(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified municipal planning or licence feed"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)
