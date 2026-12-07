"""Campo Lameiro uses the shared Gestiona announcement board reader."""
from municipio.adapters.portal import AyuntamientoAdapter
from pathlib import Path


class CampoLameiroAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter placeholder for the normal municipality pipeline."""

    @staticmethod
    def _disabled(path: Path) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._disabled(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._disabled(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._disabled(out_jsonl)

