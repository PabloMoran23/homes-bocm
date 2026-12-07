"""Adapter shell for Ribesalbes; announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class RibesalbesAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal adapter referenced by the manifest.

    No project or licence feed has been verified, so those methods return empty
    files only if called directly. The shared anuncios runner reads Gestiona.
    """

    def backfill_licencias(self, out_jsonl: Path):
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path):
        return self._write_empty(out_jsonl, "No verified municipal planning project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path, reason: str):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}
