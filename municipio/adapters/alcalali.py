"""Alcalalí announcement-board adapter (Gestiona shared reader)."""
from __future__ import annotations

from pathlib import Path
from typing import Any
import hashlib
import re
from datetime import date
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

EXPOSED_URL = "https://transparenciaalcalali.diputacionalicante.es/informacion-de-relevancia-juridica/documentos-expuestos-a-informacion-publica/"


class AlcalaliAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://alcalali.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the municipal Gestiona board and its official transparency mirror."""
        board = read_board(board_url)
        response = requests.get(EXPOSED_URL, timeout=30, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
        response.raise_for_status()
        if urlparse(response.url).hostname != urlparse(EXPOSED_URL).hostname:
            raise ValueError("Unexpected redirect from Alcalalí public-information archive")
        archive_rows = self.parse_exposed_archive(response.text, response.url)
        by_id = {row["id"]: row for row in board.anuncios}
        for row in archive_rows:
            by_id.setdefault(row["id"], row)
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=board.clicks, truncated=board.truncated)

    @staticmethod
    def parse_exposed_archive(page: str, page_url: str = EXPOSED_URL) -> list[dict[str, Any]]:
        """Parse all linked documents on the Diputación-hosted municipal archive page."""
        soup = BeautifulSoup(page, "html.parser")
        content = soup.select_one(".entry-content")
        if content is None or "Documentos expuestos a información pública" not in soup.get_text(" ", strip=True):
            raise ValueError("Alcalalí public-information archive structure was not recognized")
        rows: dict[str, dict[str, Any]] = {}
        last_record: dict[str, Any] | None = None
        for anchor in content.select('a[href]'):
            href = urljoin(page_url, anchor["href"])
            title = " ".join(anchor.get_text(" ", strip=True).split())
            if not title or urlparse(href).hostname != urlparse(page_url).hostname:
                continue
            if "/wp-content/uploads/" not in urlparse(href).path:
                continue
            if title.lower() in {"ver documentación", "ver documentacion"}:
                if last_record is not None and href not in last_record["adjuntos"]:
                    last_record["adjuntos"].append(href)
                continue
            identity = hashlib.sha256(href.encode("utf-8")).hexdigest()[:20]
            # Only dates explicitly written in the published link label are retained.
            match = re.search(r"(?:de\s+)?(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+de\s+(\d{4})", title, re.I)
            published = None
            if match:
                months = {name: n for n, name in enumerate(("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"), 1)}
                try:
                    published = date(int(match.group(3)), months[match.group(2).lower()], int(match.group(1))).isoformat()
                except ValueError:
                    pass
            record = {
                "id": "alcalali-transparencia-" + identity,
                "fuente": "transparencia_diputacion_alicante",
                "sede": urlparse(page_url).netloc,
                "documento_id": identity,
                "url": href,
                "url_listado": page_url,
                "adjuntos": [href],
                "titulo": title,
                "categoria": "Documentos expuestos a información pública",
                "fecha_publicacion": published,
            }
            last_record = rows.setdefault(identity, record)
        if not rows:
            raise ValueError("Alcalalí public-information archive exposed no documents")
        return list(rows.values())

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "disabled", "rows": 0, "reason": "No verified public planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
