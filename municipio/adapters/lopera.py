"""Lopera uses the shared Gestiona reader for its complete official notice board."""
from __future__ import annotations

import html
import urllib.request
from pathlib import Path
from typing import Any

from municipio.gestiona_board import BoardResult, _MORE, _hides_more, _opener, read_board

from municipio.adapters.portal import AyuntamientoAdapter


class LoperaAyuntamientoAdapter(AyuntamientoAdapter):
    """Portal adapter; project and licence inventories are explicitly disabled."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared Gestiona reader and fail closed on ambiguous pagination.

        The shared reader handles session cookies, parsing, and Wicket requests.
        This observer adds a Lopera-level guard: a page that advertised another
        request is only complete if the next response contains another pager or
        the previous pager is explicitly hidden by Wicket.
        """
        previous: str | None = None
        pending = None
        ambiguous = False

        def observe(request: urllib.request.Request) -> str:
            nonlocal previous, pending, ambiguous
            response = read_board_fetch(request)
            if request.get_header("Wicket-ajax"):
                next_marker = _MORE.search(html.unescape(response))
                explicitly_hidden = bool(
                    pending is not None and previous is not None
                    and _hides_more(response, previous, pending)
                )
                if next_marker is None and not explicitly_hidden:
                    ambiguous = True
                previous = html.unescape(response)
                pending = next_marker
            else:
                previous = response
                pending = _MORE.search(response)
            return response

        # Keep the read dependency injectable for deterministic parser tests.
        read_board_fetch = self.config.get("_anuncios_fetch")
        if read_board_fetch is None:
            from municipio.http import fetch_text
            opener = _opener(self.config.get("insecure_ssl") is True)

            def read_board_fetch(request: urllib.request.Request) -> str:
                return fetch_text(request, opener=opener.open, timeout=45)

        try:
            result = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)), fetch=observe)
        except Exception:  # noqa: BLE001 - preserve partial-capture semantics
            # A first-page failure has no rows, but must not be written as a
            # complete empty board by anuncios_runner.
            return BoardResult(board_url=board_url, anuncios=[], clicks=0, truncated=True)
        return BoardResult(
            board_url=result.board_url,
            anuncios=result.anuncios,
            clicks=result.clicks,
            truncated=result.truncated or ambiguous,
        )

    @staticmethod
    def _empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified reliable public project inventory")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public granted-licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
