"""Public Forcarei notice board (eSPublico)."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Callable
from urllib.request import Request

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://forcarei.sedelectronica.gal/board/"


class ForcareiAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://forcarei.sedelectronica.gal")

    def read_anuncios(self, board_url: str, *, fetch: Callable[[Request], str] | None = None,
                      sleep: Callable[[float], None] | None = None) -> BoardResult:
        """Read every page of the public, unfiltered Wicket notice list."""
        options: dict[str, Any] = {"delay_s": 0.4}
        if fetch is not None:
            options["fetch"] = fetch
        if sleep is not None:
            options["sleep"] = sleep
        result = read_board(board_url, **options)
        rows: dict[str, dict[str, Any]] = {}
        for item in result.anuncios:
            # The source document UUID is stable and globally unique. Retain a
            # stable fallback for any public row that lacks a preview UUID.
            doc_id = item.get("documento_id")
            identity = str(doc_id or item.get("url") or "|".join(
                str(item.get(k) or "") for k in
                ("expediente", "titulo", "fecha_publicacion")
            ))
            item = {**item,
                    "id": "forcarei-espublico-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
                    "fuente": "espublico",
                    "url_tablero": board_url}
            rows.setdefault(item["id"], item)
        return BoardResult(board_url=result.board_url, anuncios=list(rows.values()),
                           clicks=result.clicks, truncated=result.truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public grant register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
