"""Municipal adapter for Güéjar Sierra.

The official notice board is Gestiona and is read by ``municipio.gestiona_board``.
Planning and licence feeds are not enabled because no reliable active inventory
was verified for either.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BANDOS_URL = "https://www.guejarsierra.es/el-ayuntamiento/normativa-municipal/bandos/"


class GuejarSierraAyuntamientoAdapter(AyuntamientoAdapter):
    """Shared Gestiona board plus the municipal site's official Bando archive."""

    @staticmethod
    def parse_bandos(page: str, source_url: str = BANDOS_URL) -> list[dict[str, Any]]:
        soup = BeautifulSoup(page, "html.parser")
        rows: dict[str, dict[str, Any]] = {}
        for anchor in soup.select(".content-generica .wp-block-file > a[href]:not(.wp-block-file__button)"):
            title = anchor.get_text(" ", strip=True)
            attachment = anchor.get("href", "").strip()
            parsed = urlparse(attachment)
            if not title or parsed.scheme not in {"http", "https"} or parsed.hostname != "www.guejarsierra.es":
                continue
            identity = hashlib.sha256(f"{source_url}|{attachment}".encode()).hexdigest()[:20]
            row_id = f"guejarsierra-bando-{identity}"
            rows[row_id] = {
                "id": row_id,
                "fuente": "guejarsierra_web_bandos",
                "titulo": title,
                "categoria": "Bandos",
                "url": source_url,
                "adjuntos": [{"titulo": title, "url": attachment}],
            }
        return list(rows.values())

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the full shared Gestiona board and the official Bando list."""
        result = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        try:
            response = requests.get(
                BANDOS_URL,
                timeout=30,
                headers={"User-Agent": "homes-municipio-anuncios/1.0"},
            )
            response.raise_for_status()
            if urlparse(response.url).hostname != "www.guejarsierra.es":
                raise ValueError(f"Unexpected redirect from official Bandos page: {response.url}")
            extra = self.parse_bandos(response.text, response.url)
        except Exception:
            result.truncated = True
            return result
        by_id = {row["id"]: row for row in result.anuncios}
        for row in extra:
            by_id.setdefault(row["id"], row)
        result.anuncios = list(by_id.values())
        return result

    @staticmethod
    def _empty(path: Path, reason: str) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified current planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
