"""Municipal portal adapter for Escalonilla; notices use the shared Gestiona reader."""

from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class EscalonillaAyuntamientoAdapter(AyuntamientoAdapter):
    """No separate project/licence feeds were verified for Escalonilla."""

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return {"status": "ok", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return {"status": "ok", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
