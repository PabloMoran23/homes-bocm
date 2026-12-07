"""Adapter shell for Cogollos de la Vega's verified notice board."""
from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class CogollosDeLaVegaAyuntamientoAdapter(AyuntamientoAdapter):
    """No project or licence feed is exposed by the municipality's urbanism page."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared Gestiona pager and retain each public PDF link."""
        result = read_board(board_url)
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-cogollos-de-la-vega/1.0"})
        truncated = result.truncated
        expected_host = urlparse(board_url).hostname
        for record in result.anuncios:
            try:
                response = session.get(record["url"], timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != expected_host:
                    truncated = True
                    continue
                soup = BeautifulSoup(response.text, "html.parser")
                links = []
                for anchor in soup.select("a[href]"):
                    title = anchor.get_text(" ", strip=True)
                    if title.lower() not in {"descargar una copia", "descargar documento"}:
                        continue
                    target = urljoin(response.url, anchor["href"])
                    if urlparse(target).hostname == expected_host:
                        links.append({"titulo": title, "url": target})
                if links:
                    record["adjuntos"] = links
            except requests.RequestException:
                truncated = True
        result.truncated = truncated
        return result

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
