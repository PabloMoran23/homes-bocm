"""Adapter shell for Rairiz de Veiga's official e-sede.

Public notices are read by the shared Gestiona reader configured in the
municipal manifest. The ordinary project/licence feeds are not enabled.
"""

from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class RairizDeVeigaAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal portal adapter; announcements use ``gestiona_board``."""

    def _write_empty(self, path: Path) -> dict[str, int | str]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, int | str]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, int | str]:
        return self._write_empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, int | str]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, int | str]:
        return self._write_empty(out_jsonl)
