"""Maceda adapter; formal notices are read by the shared Gestiona reader."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

OFFICIAL_HOME = "https://www.concellodemaceda.org/"


def parse_official_bandos(page: str, page_url: str = OFFICIAL_HOME) -> list[dict[str, Any]]:
    """Read explicit BANDO cards published on the municipal website."""
    soup = BeautifulSoup(page, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for card in soup.select(".card-block"):
        category = card.select_one("h5")
        title_node = card.select_one("h4")
        if not category or "bando" not in category.get_text(" ", strip=True).lower() or not title_node:
            continue
        title = title_node.get_text(" ", strip=True)
        description = " ".join(
            p.get_text(" ", strip=True) for p in card.select("p") if p.get_text(" ", strip=True)
        )
        attachments = [
            {"titulo": a.get_text(" ", strip=True), "url": urljoin(page_url, a["href"])}
            for a in card.select("a[href]")
            if a.get("href") and not a["href"].startswith(("#", "javascript:"))
        ]
        identity = f"{page_url}|{title}|{attachments!r}"
        notice_id = "maceda-web-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        records.setdefault(notice_id, {
            "id": notice_id,
            "fuente": "web_municipal",
            "sede": "www.concellodemaceda.org",
            "documento_id": None,
            "url": page_url,
            "titulo": title,
            "categoria": category.get_text(" ", strip=True),
            "descripcion": description or None,
            "adjuntos": attachments,
        })
    return list(records.values())


class MacedaAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the Gestiona board and the explicit official-site BANDO card."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        try:
            response = requests.get(
                OFFICIAL_HOME,
                timeout=30,
                headers={"User-Agent": "homes-municipio-maceda-anuncios/1.0"},
            )
            response.raise_for_status()
            extras = parse_official_bandos(response.content.decode("utf-8"), response.url)
        except (requests.RequestException, ValueError):
            return BoardResult(board_url, board.anuncios, board.clicks, True)
        by_id = {row["id"]: row for row in board.anuncios}
        for row in extras:
            by_id.setdefault(row["id"], row)
        return BoardResult(board_url, list(by_id.values()), board.clicks, board.truncated)

    @staticmethod
    def _disabled(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {
            "status": "disabled",
            "rows": 0,
            "reason": "No verifiable public Maceda planning or granted-licence feed",
        }

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)
