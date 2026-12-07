"""Capture every public list exposed by Catoira's electronic notice board."""
from __future__ import annotations

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BASE = "https://catoira.sedelectronica.gal"
BOARD_LISTS = (
    f"{BASE}/board",
    f"{BASE}/board/975040b6-f59b-11de-b600-00237da12c6a",  # Anuncios
    f"{BASE}/board/975b37c8-f59b-11de-b600-00237da12c6a",  # Axudas e Subvencións
    f"{BASE}/board/974e6d5e-f59b-11de-b600-00237da12c6a",  # Bandos
    f"{BASE}/board/9753e838-f59b-11de-b600-00237da12c6a",  # Emprego Público
    f"{BASE}/board/97521486-f59b-11de-b600-00237da12c6a",  # Ordenanzas e regulamentos
    f"{BASE}/board/9755bc62-f59b-11de-b600-00237da12c6a",  # Órganos de goberno
    f"{BASE}/board/97579028-f59b-11de-b600-00237da12c6a",  # Orzamento
    f"{BASE}/board/975963e4-f59b-11de-b600-00237da12c6a",  # Urbanismo
)


class CatoiraAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the all-notices list and every category list from the official sitemap."""
        all_rows: dict[str, dict] = {}
        clicks = 0
        truncated = False
        for url in BOARD_LISTS:
            result = read_board(url, delay_s=0)
            clicks += result.clicks
            truncated = truncated or result.truncated
            for row in result.anuncios:
                all_rows.setdefault(row["id"], row)
        return BoardResult(board_url=board_url, anuncios=list(all_rows.values()), clicks=clicks, truncated=truncated)

    # This municipality's official portal does not expose a verified planning feed.
    def backfill_licencias(self, out_jsonl):
        return {"count": 0, "disabled": True, "reason": "Licencias no habilitadas para este municipio"}

    def update_licencias(self, out_jsonl, state_path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl):
        return {"count": 0, "disabled": True, "reason": "Sin feed de planeamiento oficial verificado"}

    def update_proyectos(self, out_jsonl, state_path):
        return self.backfill_proyectos(out_jsonl)
