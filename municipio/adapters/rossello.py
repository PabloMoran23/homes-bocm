"""Rosselló uses an official eSPublico Gestiona electronic notice board."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class RosselloAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.rossello.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Capture the complete public board and add document preview attachments."""
        result = read_board(board_url)
        failed_detail = False
        for row in result.anuncios:
            try:
                req = Request(row["url"], headers={"User-Agent": self.config.get("user_agent", "homes-municipio-rossello/1.0")})
                with urlopen(req, timeout=30) as response:
                    body = response.read(2_000_001)
                if len(body) > 2_000_000:
                    failed_detail = True
                    continue
                page = body.decode("utf-8", "replace")
                links = re.findall(r'<iframe[^>]+src=["\']([^"\']*/preview/pdf/[^"\']+)', page, re.I)
                links += re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>\s*(?:<[^>]+>)*\s*Descarregar una còpia', page, re.I)
                row["adjuntos"] = list(dict.fromkeys(urljoin(row["url"], link) for link in links))
            except Exception:
                # The notice itself remains useful; detail failures indicate a partial capture.
                failed_detail = True
        result.truncated = result.truncated or failed_detail
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
