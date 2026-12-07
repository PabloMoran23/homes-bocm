"""Coles municipal notice capture, using the shared Gestiona reader."""
from pathlib import Path
from typing import Any
from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import read_board


class ColesAyuntamientoAdapter(AyuntamientoAdapter):
    """The official municipal seat is Gestiona; notice pagination is shared."""
    def read_anuncios(self, board_url: str):
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No reliable public planning feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No public licence register verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
