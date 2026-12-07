"""Adapter shell for Oria; announcements use the shared Gestiona reader."""
from __future__ import annotations

from pathlib import Path
import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


ARCHIVE_URL = "https://www.oria.es/Servicios/cmsdipro/index.nsf/tablon_view.xsp?p=Oria"


class OriaAyuntamientoAdapter(AyuntamientoAdapter):
    """Oria currently has no verified public planning or licence inventory."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Keep Gestiona's session-aware reader for the live official board. The
        # municipality also links a historical Diputación CMS board; its host
        # rejects anonymous reads, so preserve the live rows but mark coverage
        # partial until that mirror can be read.
        result = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        try:
            response = requests.get(
                ARCHIVE_URL,
                timeout=20,
                headers={"User-Agent": self.config.get("user_agent", "homes-municipio-oria/1.0")},
            )
            response.raise_for_status()
            # The live archive page requires its own parser and must never be
            # silently treated as captured merely because it returned HTML.
            result.truncated = True
        except requests.RequestException:
            result.truncated = True
        return result

    def backfill_proyectos(self, out_jsonl: Path):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
