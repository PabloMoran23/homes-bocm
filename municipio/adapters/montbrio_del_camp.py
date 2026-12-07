"""Municipal adapter for Montbrió del Camp's public notice board.

The current board is ePublico Gestiona and is read with the shared Gestiona
reader. The municipality's transparency portal also advertises its former
e-TAULER board through 2017; that link currently returns only the generic
e-TAULER application shell, so historical coverage is marked truncated.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

LEGACY_BOARD_URL = "https://tauler.seu.cat/inici.do?idens=4308840003"


class MontbrioDelCampAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://montbriodelcamp.eadministracio.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use shared Gestiona pagination and flag the inaccessible legacy archive."""
        current = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )
        # The official Seu-e.cat transparency page directs pre-2018 notices to
        # this endpoint. Keep a bounded public read; the current endpoint redirects
        # to a generic SPA shell with no records or usable archive link.
        try:
            request = Request(LEGACY_BOARD_URL, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
            with urlopen(request, timeout=30) as response:
                response.read(2_000_001)
        except Exception:  # noqa: BLE001 - preserve current list, report archive gap
            pass
        # A successful HTTP response alone is not archival coverage. The legacy
        # route currently serves a generic SPA shell; no record parser or verified
        # pagination contract is available, so this source cannot be marked complete.
        archive_unavailable = True
        return BoardResult(
            board_url=current.board_url,
            anuncios=current.anuncios,
            clicks=current.clicks,
            truncated=current.truncated or archive_unavailable,
        )

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public feed of active planning cases")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
