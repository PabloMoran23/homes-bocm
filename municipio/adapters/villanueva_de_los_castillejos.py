"""Municipal publications reader for Villanueva de los Castillejos.

The official notice board is Gestiona, so announcements use the shared reader
and its session-aware pagination without subject or date filters.
"""
from __future__ import annotations

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class VillanuevaDeLosCastillejosAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )

    # The municipality has no verified public licences or independent project
    # register; those pipeline outputs are disabled in its manifest.
    def backfill_licencias(self, out_jsonl):
        raise NotImplementedError("licencias desactivadas")

    def update_licencias(self, out_jsonl, state_path):
        raise NotImplementedError("licencias desactivadas")

    def backfill_proyectos(self, out_jsonl):
        raise NotImplementedError("proyectos desactivados")

    def update_proyectos(self, out_jsonl, state_path):
        raise NotImplementedError("proyectos desactivados")
