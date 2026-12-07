"""Marmolejo's official Gestiona notice board uses the shared reader."""
from __future__ import annotations

import re
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

_PDF_LINK = re.compile(r"(?:src|href)=[\"']([^\"']+\.pdf(?:\?[^\"']*)?)[\"']", re.I)


class MarmolejoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://marmolejo.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use shared Gestiona pagination and expose PDFs from public previews."""
        result = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        attachment_errors = False
        for row in result.anuncios:
            try:
                request = urllib.request.Request(
                    row["url"],
                    headers={"User-Agent": self.config.get("user_agent", "homes-municipio-marmolejo/1.0")},
                )
                with urllib.request.urlopen(request, timeout=30) as response:
                    page = response.read(2_000_001)
                if len(page) > 2_000_000:
                    attachment_errors = True
                    continue
                html = page.decode("utf-8", "replace")
                row["adjuntos"] = list(dict.fromkeys(urljoin(row["url"], href) for href in _PDF_LINK.findall(html)))
            except (OSError, KeyError, ValueError):
                attachment_errors = True
        result.truncated = result.truncated or attachment_errors
        return result

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
