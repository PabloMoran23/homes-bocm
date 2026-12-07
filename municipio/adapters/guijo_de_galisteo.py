"""Guijo de Galisteo uses the shared paginated Gestiona notice-board reader."""
from pathlib import Path

from municipio.adapters.portal import AyuntamientoAdapter


class GuijoDeGalisteoAyuntamientoAdapter(AyuntamientoAdapter):
    """Project/licence adapter placeholder; notices use municipio.gestiona_board."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        raise NotImplementedError("No reliable municipal planning feed is configured")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        raise NotImplementedError("Licences are outside this notice capture")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
