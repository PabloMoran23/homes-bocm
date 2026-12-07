"""Adapter shell for Humanes (Guadalajara).

Announcement capture is handled by the shared Gestiona reader configured in
the municipality manifest. The municipality has no verified continuous public
planning-project feed, so the standard project and licence outputs stay empty.
"""

from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class HumanesAyuntamientoAdapter(AyuntamientoAdapter):
    """Keep the normal portal adapter contract for the municipal pipeline."""

    def _write_empty(self, path: Path) -> dict[str, int | str]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, int | str]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, int | str]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, int | str]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, int | str]:
        return self.backfill_proyectos(out_jsonl)
