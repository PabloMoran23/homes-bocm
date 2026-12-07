"""Municipal adapter for O Incio.

Notice capture uses the shared Gestiona board reader configured in the manifest.
No reliable public planning or granted-licence feed was verified.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class OIncioAyuntamientoAdapter(AyuntamientoAdapter):
    """Required portal adapter; project and licence outputs are intentionally empty."""

    @staticmethod
    def _write_empty(out_jsonl: Path, *, reason: str) -> dict[str, object]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "written": 0, "disabled": True, "reason": reason}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._write_empty(out_jsonl, reason="No verified public planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._write_empty(out_jsonl, reason="No verified public granted-licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_licencias(out_jsonl)
