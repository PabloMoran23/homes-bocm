"""Public notice capture for Zurgena.

The current board is Gestiona and is read through the shared session-aware
reader. The municipality also links a historical public board hosted by
Dipalme; that source is probed read-only and a failure marks the combined
capture incomplete.
"""
from __future__ import annotations

from pathlib import Path
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

CURRENT_BOARD = "https://zurgena.sedelectronica.es/board/"
HISTORIC_BOARD = "https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?p=SedeZurgena"
LEGACY_BOARD = "https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablon_view_entidad.xsp?p=SedeZurgena"
CATEGORY_BOARD = "https://www.dipalme.org/Servicios/cmsdipro/index.nsf/tablon_view_categoria123.xsp?p=SedeZurgena"
MUNICIPAL_ARCHIVE = "https://www.zurgena.es/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?p=Zurgena"
USER_AGENT = "homes-municipio-zurgena/1.0"


class ZurgenaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config=None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://zurgena.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona handles the live board's Wicket pagination and stable IDs.
        live = read_board(board_url)
        rows = {row["id"]: row for row in live.anuncios}
        truncated = live.truncated
        clicks = live.clicks

        # These are the municipality's own legacy board and historical archive
        # on the Diputación site. Do not silently call a blocked archive complete.
        for archive_url in (HISTORIC_BOARD, LEGACY_BOARD, CATEGORY_BOARD, MUNICIPAL_ARCHIVE):
            try:
                request = Request(archive_url, headers={"User-Agent": USER_AGENT})
                with urlopen(request, timeout=30) as response:
                    body = response.read(2_000_001)
                if len(body) > 2_000_000:
                    truncated = True
                    continue
                # The archive UI has interactive year groups and a separate
                # legacy row view. They are currently protected by a bot-check;
                # until parsed, never treat their responses as empty/complete.
                truncated = True
            except Exception:  # noqa: BLE001 - preserve current-board rows on archive failure
                truncated = True

        return BoardResult(
            board_url=board_url,
            anuncios=list(rows.values()),
            clicks=clicks,
            truncated=truncated,
        )

    # This municipality has no verified public project feed or public licence
    # register. These methods keep the portal adapter contract explicit.
    def backfill_licencias(self, out_jsonl: Path):
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)
