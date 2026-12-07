"""Adapter shell for Beniparrell's verified municipal sources.

Notices are read by the shared Gestiona reader configured in manifest.yaml.
No project or granted-licence feed was verified, so those disabled endpoints
write deterministic empty outputs if explicitly invoked.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter


class BeniparrellAyuntamientoAdapter(AyuntamientoAdapter):
    slug = "beniparrell"
    base_url = "https://beniparrell.sedelectronica.es"

    @staticmethod
    def _write_empty(path: Path, *, feed: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "ok", "rows": 0, "source": feed}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, feed="no_verified_public_licence_feed")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self.backfill_licencias(out_jsonl)
        Path(state_path).write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        return result

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, feed="no_verified_public_planning_feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        return result
