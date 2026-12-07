"""Pantoja adapter; notice capture uses the shared Gestiona board reader."""
from __future__ import annotations

import http.cookiejar
import urllib.request
from pathlib import Path
from typing import Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board
from municipio.http import fetch_text


def _read_board_resilient(
    board_url: str,
    *,
    fetch: Callable[[urllib.request.Request], str],
) -> BoardResult:
    """Use the shared parser and retain rows if a later AJAX fetch fails."""
    requests = 0

    def fetch_pages(request: urllib.request.Request) -> str:
        nonlocal requests
        requests += 1
        try:
            return fetch(request)
        except Exception:
            # An empty AJAX response leaves the shared reader's previous
            # "Mostrar más" link in place, so it returns collected rows with
            # truncated=True. A failed initial listing still propagates.
            if requests == 1:
                raise
            return ""

    return read_board(board_url, fetch=fetch_pages)


class PantojaAyuntamientoAdapter(AyuntamientoAdapter):
    """No verified project/licence register is currently exposed for capture."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona paginates through a session-bound Wicket request. Keep one
        # cookie jar for the initial board and every exposed page.
        opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        return _read_board_resilient(
            board_url,
            fetch=lambda request: fetch_text(request, opener=opener.open, timeout=45),
        )

    def _empty(self, out_jsonl: Path, reason: str) -> dict[str, object]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(
            out_jsonl,
            "No verified public municipal planning/project inventory; see manifest notes",
        )

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl, "No verified public register of granted licences")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_licencias(out_jsonl)
