"""Adapter for Abrucena's public municipal notice boards."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

LEGACY_BOARD = "https://www.abrucena.es/Servicios/cmsdipro/index.nsf/tablon_view_categoria123.xsp?p=abrucena"
_DATE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_REJECTED = re.compile(r"request rejected|support ID|identificaci[oó]n de soporte", re.I)


def _iso(text: str) -> str | None:
    m = _DATE.search(text)
    if not m:
        return None
    try:
        return datetime(int(m.group(3)), int(m.group(2)), int(m.group(1))).date().isoformat()
    except ValueError:
        return None


def parse_legacy_page(page: str, page_url: str) -> list[dict]:
    """Parse visible municipal archive items, retaining the source's labels."""
    soup = BeautifulSoup(page, "html.parser")
    out: dict[str, dict] = {}
    for a in soup.select('a[href]'):
        href = a.get("href", "")
        if "tablon.xsp" not in href or "documentId=" not in href:
            continue
        title = a.get_text(" ", strip=True)
        if not title:
            continue
        url = urljoin(page_url, href)
        if urlparse(url).hostname not in {"www.abrucena.es", "abrucena.es"}:
            continue
        block = a.find_parent(["tr", "li", "div"]) or a.parent
        text = block.get_text(" ", strip=True)
        document_id = re.search(r"documentId=([^&]+)", url, re.I)
        identity = document_id.group(1) if document_id else url
        row = {
            "id": "abrucena-legacy-" + hashlib.sha256(identity.encode()).hexdigest()[:20],
            "fuente": "abrucena_dipalme_tablon",
            "url": url,
            "titulo": title,
        }
        date = _iso(text)
        if date:
            row["fecha_publicacion"] = date
        out[row["id"]] = row
    return list(out.values())


class AbrucenaAyuntamientoAdapter(AyuntamientoAdapter):
    """Union of the active Gestiona board and the dedicated municipal archive."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        active = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        legacy_rows: list[dict] = []
        legacy_truncated = False
        try:
            response = requests.get(
                LEGACY_BOARD,
                timeout=30,
                headers={"User-Agent": "Mozilla/5.0 (compatible; homes-municipio/1.0)"},
            )
            response.raise_for_status()
            if _REJECTED.search(response.text):
                raise RuntimeError("el espejo histórico rechazó la solicitud pública")
            legacy_rows = parse_legacy_page(response.text, response.url)
            if not legacy_rows:
                raise RuntimeError("el espejo histórico no expuso registros parseables")
        except (requests.RequestException, RuntimeError, ValueError):
            legacy_truncated = True

        by_id = {row["id"]: row for row in active.anuncios}
        by_id.update({row["id"]: row for row in legacy_rows})
        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=active.clicks,
            truncated=active.truncated or legacy_truncated,
        )

    @staticmethod
    def _write_empty(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
