"""Adapter shell for La Zarza's official Gestiona portal.

The official notice board uses Gestiona and is read by the shared board reader.
The municipality has no verified public planning-project or licence feed.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class LaZarzaAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal portal adapter; announcement capture uses the shared reader."""

    def _empty(self, path: Path, reason: str) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "disabled": True, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public planning-project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Fallback read path; the manifest intentionally selects Gestiona shared reader."""
        config = self.config
        return read_board(
            board_url,
            delay_s=float(config.get("request_delay_s") or 0.4),
            insecure_ssl=config.get("insecure_ssl") is True,
            user_agent=str(config.get("user_agent") or "homes-municipio-la-zarza/1.0"),
        )
