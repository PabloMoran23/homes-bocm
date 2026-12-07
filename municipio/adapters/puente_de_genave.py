"""Adapter shell for Puente de Génave.

Public notices are read by the shared Gestiona reader configured in the manifest.
No reliable public planning or granted-licence feed was verified.
"""

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class PuenteDeGenaveAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
