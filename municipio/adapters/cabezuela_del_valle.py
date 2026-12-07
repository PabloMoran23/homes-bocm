"""Municipal portal adapter for Cabezuela del Valle.

Public notices are read by the shared Gestiona board reader configured in the
municipal manifest. No reliable public planning-project or granted-licence
inventory has been verified, so those methods intentionally emit no records.
"""
from __future__ import annotations

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class CabezuelaDelValleAdapter(AyuntamientoAdapter):
    def _empty(self, out_jsonl: Path, reason: str) -> dict[str, object]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl, "No verified public register of granted licences")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, object]:
        return self._empty(out_jsonl, "No verified public planning/project inventory")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, object]:
        return self.backfill_proyectos(out_jsonl)
