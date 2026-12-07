"""Adapter for Santisteban del Puerto's official Gestiona notice board."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class SantistebanDelPuertoAdapter(AyuntamientoAdapter):
    """The official municipal board is read with the shared Gestiona reader."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
        )

    @staticmethod
    def _write_empty(path: Path) -> dict[str, object]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No se ha verificado un inventario municipal fiable de planeamiento ni un registro público de licencias."}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_licencias(out_jsonl)
