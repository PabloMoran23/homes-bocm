"""Adapter shell for Paterna del Campo; notices use the shared Gestiona reader."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request
from urllib.error import HTTPError

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, parse_rows, read_board
from municipio.http import PortalReadError, fetch_text


HOMEPAGE_URL = "https://paternadelcampo.sedelectronica.es/"


class PaternaDelCampoAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the Gestiona board and account for its homepage announcement module."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # The board is the primary list and uses the shared session-aware reader.
        result = read_board(board_url)
        try:
            homepage = fetch_text(Request(HOMEPAGE_URL, headers={"User-Agent": "homes-municipio-anuncios/1.0"}))
        except (HTTPError, URLError, OSError, PortalReadError, TimeoutError):
            # The municipal homepage currently redirects in a loop from this
            # runtime. Keep the board rows, but never declare the combined
            # official listing complete while this dedicated module is unread.
            result.truncated = True
            return result

        # Some Gestiona homepage deployments expose the same row markup as the
        # board. Merge any rows that can be parsed without filtering.
        homepage_rows = parse_rows(homepage, board_url)
        by_id = {row["id"]: row for row in result.anuncios}
        by_id.update({row["id"]: row for row in homepage_rows})
        result.anuncios = list(by_id.values())
        # The homepage module has a separate “Más publicaciones” pager. Until
        # the complete widget pager is confirmed, its presence remains a gap.
        result.truncated = True
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}
