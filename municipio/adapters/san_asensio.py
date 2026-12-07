"""Municipal portal adapter and official notice-board reader for San Asensio."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board
from municipio.http import fetch_text


OWN_BOARD = "https://sanasensio.sedelectronica.es/board/"
SHARED_BOARD = "https://mcdesarturisabss.sedelectronica.es/board/"
_JOINT_MUNICIPALITIES = re.compile(r"un[ií][oó]n de los municipios", re.I)
_OTHER_TOWNS = re.compile(r"\b(?:briones|abalos|san vicente(?: de la sonsierra)?)\b", re.I)


def _read_attachments(record: dict[str, Any]) -> list[dict[str, str]]:
    page = fetch_text(Request(str(record["url"]), headers={"User-Agent": "homes-municipio-anuncios/1.0"}))
    soup = BeautifulSoup(page, "html.parser")
    links: dict[str, dict[str, str]] = {}
    for anchor in soup.select("a[href]"):
        title = anchor.get_text(" ", strip=True)
        if "descargar" not in _fold(title):
            continue
        href = urljoin(str(record["url"]), anchor["href"])
        links.setdefault(href, {"titulo": title, "url": href})
    return list(links.values())


def _fold(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value or "")
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn").casefold()


def _belongs_to_san_asensio(record: dict[str, Any]) -> bool:
    """Resolve jurisdiction on the four-municipality board, not notice topic."""
    text = " ".join(str(record.get(key) or "") for key in ("titulo", "descripcion", "expediente"))
    folded = _fold(text)
    return (
        "san asensio" in folded
        or "davalillo" in folded
        or bool(_JOINT_MUNICIPALITIES.search(text))
    )


def _jurisdiction_unresolved(record: dict[str, Any]) -> bool:
    text = " ".join(str(record.get(key) or "") for key in ("titulo", "descripcion", "expediente"))
    return not _belongs_to_san_asensio(record) and not _OTHER_TOWNS.search(_fold(text))


class SanAsensioAyuntamientoAdapter(AyuntamientoAdapter):
    """Reader for the standalone and shared official Gestiona boards."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sanasensio.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        rows: dict[str, dict[str, Any]] = {}
        truncated = False
        clicks = 0
        unresolved_shared_records = False
        # board_url comes from the manifest and is the authoritative standalone
        # board. The additional shared Gestiona mirror is checked as well.
        sources = (board_url, SHARED_BOARD)
        for source in dict.fromkeys(sources):
            try:
                result = read_board(source)
            except Exception:
                truncated = True
                continue
            clicks += result.clicks
            truncated = truncated or result.truncated
            for record in result.anuncios:
                if source == SHARED_BOARD:
                    if not _belongs_to_san_asensio(record):
                        unresolved_shared_records = unresolved_shared_records or _jurisdiction_unresolved(record)
                        continue
                if str(record["id"]) in rows:
                    continue
                try:
                    record = {**record, "adjuntos": _read_attachments(record)}
                except Exception:
                    truncated = True
                    record = {**record, "adjuntos": []}
                rows[str(record["id"])] = record
        # This shared board does not expose a town field. Records naming none of
        # its four municipalities cannot be safely assigned to this manifest.
        truncated = truncated or unresolved_shared_records
        return BoardResult(
            board_url=board_url,
            anuncios=list(rows.values()),
            clicks=clicks,
            truncated=truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
