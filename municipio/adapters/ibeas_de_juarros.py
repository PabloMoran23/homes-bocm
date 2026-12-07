"""Adapter shell for Ibeas de Juarros.

The municipal notice board is Gestiona and is read by the shared
``municipio.gestiona_board`` implementation. There is no verified planning or
licence feed to populate the normal project/licence outputs.
"""

from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class IbeasDeJuarrosAyuntamientoAdapter(AyuntamientoAdapter):
    """Keep the portal adapter registry contract for this municipality."""

    @staticmethod
    def _empty(path: Path) -> dict[str, int | str]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, int | str]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, int | str]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, int | str]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, int | str]:
        return self._empty(out_jsonl)
