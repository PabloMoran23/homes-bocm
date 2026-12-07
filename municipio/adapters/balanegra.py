"""Balanegra official notice board reader.

The current board is Gestiona. The town's Diputación-hosted site exposes an
older dedicated municipal notice list; it is probed as a second official source
and reported as a coverage gap while its public endpoint rejects anonymous
reads.
"""
from __future__ import annotations

from pathlib import Path
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

LEGACY_BOARD = "https://www.balanegra.es/Servicios/cmsdipro/index.nsf/tablon_view_entidad_rol.xsp?p=Balanegra"


class BalanegraAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl: Path):
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return {"count": 0, "disabled": True}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        current = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        truncated = current.truncated
        try:
            request = Request(LEGACY_BOARD, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
            with urlopen(request, timeout=30) as response:
                body = response.read().decode("utf-8", "replace")
            # Do not mistake the host's WAF denial page for an empty archive.
            if ("Request Rejected" in body or "URL solicitada fue rechazada" in body
                    or 'window["bobcmn"]' in body or "TSPD/" in body):
                truncated = True
        except Exception:  # noqa: BLE001 - preserve current board when optional mirror fails
            truncated = True
        return BoardResult(board_url=board_url, anuncios=current.anuncios,
                           clicks=current.clicks, truncated=truncated)
