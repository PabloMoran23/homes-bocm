"""Municipal notices for Las Ventas con Peña Aguilera.

The official e-office uses Gestiona, so its board is read with the shared reader.
The municipal site also exposes a separate public file archive named "Bandos";
its listed files are unioned with the current board notices.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://ventasconpenaaguilera.sedelectronica.es/board/"
BANDOS_URL = "https://ventaspa.com/bandos/"
_DATE = re.compile(r"\b(\d{2})-(\d{2})-(\d{4})\b")


def parse_bandos(html: str, page_url: str = BANDOS_URL) -> list[dict[str, Any]]:
    """Parse all files rendered in the official municipal Bandos archive page."""
    soup = BeautifulSoup(html, "html.parser")
    records: dict[str, dict[str, Any]] = {}
    for item in soup.select(".wpfd_list .file[data-id]"):
        file_id = (item.get("data-id") or "").strip()
        category_id = (item.get("data-catid") or "").strip()
        link = item.select_one("a.wpfd_downloadlink[href]")
        title = (link.get("title") or link.get_text(" ", strip=True)) if link else ""
        if not file_id or not category_id or not link or not title:
            continue
        source_url = link["href"]
        parsed = urlparse(source_url)
        if parsed.scheme != "https" or parsed.hostname != "ventaspa.com":
            continue
        stable_id = "ventaspa-bandos-" + hashlib.sha256(
            f"{category_id}|{file_id}".encode("utf-8")
        ).hexdigest()[:20]
        dated = item.select_one(".file-dated")
        date_text = dated.get_text(" ", strip=True) if dated else ""
        date_match = _DATE.search(date_text)
        modified = None
        if date_match:
            day, month, year = (int(value) for value in date_match.groups())
            try:
                modified = datetime(year, month, day).date().isoformat()
            except ValueError:
                modified = None
        records.setdefault(stable_id, {
            "id": stable_id,
            "fuente": "archivo_municipal_bandos",
            "url": source_url,
            "source_url": page_url,
            "titulo": title.strip(),
            "categoria": "Bandos (archivo municipal)",
            "documento_id": file_id,
            "archivo_categoria_id": category_id,
            "fecha_modificacion": modified,
            "adjuntos": [source_url],
        })
    # A missing container is an invalid/partial source response, not an empty archive.
    if not soup.select_one(".wpfd_list"):
        raise ValueError(f"La página Bandos no contiene el listado esperado: {page_url}")
    return list(records.values())


class LasVentasConPenaAguileraAdapter(AyuntamientoAdapter):
    """Reader for the Gestiona board and the municipal Bandos file archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url)
        rows = {
            row["id"]: {**row, "source_url": board_url}
            for row in board.anuncios
        }
        truncated = board.truncated
        try:
            response = requests.get(
                BANDOS_URL,
                timeout=30,
                headers={"User-Agent": "homes-municipio-anuncios/1.0"},
            )
            response.raise_for_status()
            if urlparse(response.url).hostname != "ventaspa.com":
                raise ValueError(f"Redirección fuera del dominio municipal: {response.url}")
            for row in parse_bandos(response.text, response.url):
                rows.setdefault(row["id"], row)
        except (requests.RequestException, ValueError):
            truncated = True
        return BoardResult(
            board_url=board_url,
            anuncios=list(rows.values()),
            clicks=board.clicks,
            truncated=truncated,
        )

    # Notice capture is enabled; unrelated project/licence feeds were not verified.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No reliable current planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}
