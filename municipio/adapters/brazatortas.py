"""Brazatortas public notices from Gestiona and the Diputación mirror."""
from __future__ import annotations

import re
import ssl
import urllib.request
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


GESTIONA_BOARD = "https://brazatortas.sedelectronica.es/board/"
DIPUTACION_BOARD = "https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=105"
USER_AGENT = "homes-municipio-anuncios/1.0"


def _read_diputacion_board(board_url: str = DIPUTACION_BOARD) -> BoardResult:
    """Read the municipality-specific eTablon mirror when its public app works.

    The Diputación page links this entity-specific board as Brazatortas' official
    notice-board mirror. The current JSF application returns an error page; do
    not interpret that page as an empty board.
    """
    request = urllib.request.Request(board_url, headers={"User-Agent": USER_AGENT})
    context = ssl._create_unverified_context()
    with urllib.request.urlopen(request, timeout=30, context=context) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("Diputación eTablon response exceeds 2 MB")
    page = raw.decode("iso-8859-1", "replace")
    if "Cant instantiate class" in page or "BeanEntidad" in page:
        raise RuntimeError("Diputación eTablon application error: BeanEntidad")

    # eTablon currently fails before rendering its listing. Fail closed if its
    # markup changes; a successful HTTP status alone does not prove completeness.
    if not re.search(r"(?i)tabl[oó]n|edict", page):
        raise ValueError("Diputación eTablon response is not a recognizable board")
    if re.search(r"(?i)no (?:se han encontrado|hay) (?:publicaciones|anuncios|edictos)", page):
        return BoardResult(board_url=board_url, anuncios=[], clicks=0, truncated=False)
    raise ValueError("Diputación eTablon listing format is not verified")


class BrazatortasAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture all public notices from both official municipal boards."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://brazatortas.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Use the shared Gestiona reader for the sede's Wicket pagination and
        # stable notice IDs. Add the separate Diputación-hosted municipal board.
        gestiona = read_board(board_url or GESTIONA_BOARD)
        truncated = gestiona.truncated
        rows = {row["id"]: row for row in gestiona.anuncios}
        clicks = gestiona.clicks
        try:
            mirror = _read_diputacion_board()
        except Exception:
            # Preserve the readable source, while preventing an incomplete
            # multi-source snapshot from retiring notices from the mirror.
            truncated = True
        else:
            truncated = truncated or mirror.truncated
            clicks += mirror.clicks
            for row in mirror.anuncios:
                rows.setdefault(row["id"], row)
        return BoardResult(
            board_url=board_url or GESTIONA_BOARD,
            anuncios=list(rows.values()),
            clicks=clicks,
            truncated=truncated,
        )

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "Public licence register not verified")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
