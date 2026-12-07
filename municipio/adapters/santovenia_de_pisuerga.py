"""Municipal portal adapter; public notices use the shared Gestiona reader."""
from __future__ import annotations

import re
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board
from municipio.http import fetch_text

_PDF_PREVIEW = re.compile(r'<iframe[^>]+src="([^"]+)"', re.I)
_DOWNLOAD = re.compile(r'<a[^>]+href="([^"]+)"[^>]*>\s*<span[^>]*>\s*</span>\s*Descargar una copia', re.I | re.S)


class SantoveniaDePisuergaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for Santovenia's official esPublico Gestiona electronic office."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        result = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        # Gestiona's shared reader supplies the stable public preview URL. The
        # preview page may also expose a direct PDF and a download route.
        for notice in result.anuncios:
            preview_url = notice.get("url")
            if not preview_url or "/preview-document/" not in preview_url:
                continue
            request = urllib.request.Request(
                preview_url,
                headers={"User-Agent": "homes-municipio-santovenia/1.0"},
            )
            try:
                page = fetch_text(request, timeout=30, attempts=1)
            except Exception:  # noqa: BLE001 - keep the notice, flag missing detail
                result.truncated = True
                continue
            attachments = []
            for match, label in ((_PDF_PREVIEW.search(page), "Vista PDF"), (_DOWNLOAD.search(page), "Descargar una copia")):
                if match:
                    link = urljoin(preview_url, match.group(1))
                    if all(item["url"] != link for item in attachments):
                        attachments.append({"url": link, "titulo": label})
            if attachments:
                notice["adjuntos"] = attachments
        return result

    @staticmethod
    def _disabled(out_jsonl: Path, reason: str) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified reliable municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
