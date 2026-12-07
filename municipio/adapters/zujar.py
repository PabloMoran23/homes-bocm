"""Municipal adapter for Zújar (Granada).

Official notices are read by the shared Gestiona reader configured in the manifest.
This adapter supplies the ordinary portal contract; project and licence capture are
intentionally disabled because no complete public inventory was verified.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class ZujarAyuntamientoAdapter(AyuntamientoAdapter):
    """Zújar portal adapter; announcements use ``municipio.gestiona_board``."""

    @staticmethod
    def _write_empty(path: Path) -> dict[str, object]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)
