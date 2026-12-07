"""Tous municipal notice board, read with the shared Gestiona reader."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.request import Request

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, _opener, read_board
from municipio.http import fetch_text


class TousAyuntamientoAdapter(AyuntamientoAdapter):
    """Public Tous board and inert methods for disabled project/licence feeds."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        evidence = Path(self.config.get("evidence_dir", ""))
        evidence.mkdir(parents=True, exist_ok=True)
        opener = _opener(False)
        visited: list[str] = []

        def capture(request: Request) -> str:
            visited.append(request.full_url)
            body = fetch_text(request, opener=opener.open, timeout=45)
            filename = evidence / f"board-page-{len(visited):03d}.html"
            filename.write_text(body, encoding="utf-8")
            return body

        result = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            fetch=capture,
        )
        (evidence / "board-capture.json").write_text(
            json.dumps(
                {
                    "board_url": board_url,
                    "pages_visited": visited,
                    "pages": len(visited),
                    "rows": len(result.anuncios),
                    "clicks": result.clicks,
                    "truncated": result.truncated,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        return result

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified active municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
