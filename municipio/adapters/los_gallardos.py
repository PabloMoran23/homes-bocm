"""Municipal adapter for Los Gallardos (Almería).

Its official notice board is Gestiona, so anuncios_runner uses the shared
Gestiona reader selected by the manifest. The adapter implements the project
and licence interface while those feeds remain unverified/disabled.
"""
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


LEGACY_BOARD = ("https://www.losgallardos.es/Servicios/cmsdipro/index.nsf/"
                "tablon_view_entidad_rol.xsp?p=Gallardos")


class LosGallardosAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared Gestiona reader and probe the official pre-migration archive.

        The legacy Dipalme board was linked by the live sede as the board used
        before 20 September 2026. A challenge page or changed markup is a
        coverage gap, so retain the current records and mark the union partial.
        """
        current = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        truncated = current.truncated
        try:
            response = requests.get(LEGACY_BOARD, timeout=25, headers={
                "User-Agent": self.config.get("user_agent", "homes-municipio-los-gallardos/1.0")
            })
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            body = soup.get_text(" ", strip=True).lower()
            # Dipalme returns a JavaScript/human-check page to anonymous reads.
            if "please enable javascript" in body or "visitante humano" in body:
                truncated = True
            else:
                # Do not silently call an unfamiliar/empty response complete.
                # The archive's pagination and record schema need verification.
                truncated = True
        except requests.RequestException:
            truncated = True
        current.truncated = truncated
        return current

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl, "No verified official planning/project feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
