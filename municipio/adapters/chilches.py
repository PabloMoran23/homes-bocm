"""Municipal adapter for Chilches/Xilxes.

The official announcement board is a Gestiona site, so normal capture uses
the shared paginated Gestiona reader configured by the municipal manifest.
"""

from __future__ import annotations

from municipio.gestiona_board import BoardResult, read_board


class ChilchesAyuntamientoAdapter:
    """Small adapter entry point for callers that need the town's board."""

    slug = "chilches"
    board_url = "https://xilxes.sedelectronica.es/board/"

    def read_anuncios(self, board_url: str = board_url) -> BoardResult:
        return read_board(board_url)
