"""Adapter shell for Las Valeras; the municipal board uses shared Gestiona reader."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


_PDF_FRAME = re.compile(r'<iframe\b(?=[^>]*\bsrc=["\']([^"\']+)["\'])(?=[^>]*\btitle=["\']([^"\']*)["\'])[^>]*>', re.I)


def parse_preview_attachment(preview_html: str, preview_url: str) -> dict[str, str] | None:
    """Return the PDF embedded by an official Gestiona preview, if exposed."""
    match = _PDF_FRAME.search(preview_html)
    if not match:
        return None
    target = urljoin(preview_url, match.group(1))
    parsed = urlparse(target)
    if parsed.scheme != "https" or parsed.hostname != urlparse(preview_url).hostname:
        return None
    if not parsed.path.lower().endswith(".pdf"):
        return None
    return {"titulo": re.sub(r"\s+", " ", match.group(2)).strip(), "url": target}


class LasValerasAyuntamientoAdapter(AyuntamientoAdapter):
    """No planning or licence feed is configured for this municipality."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared Gestiona pager, then retain exposed official PDF links."""
        result = read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
        truncated = result.truncated
        for row in result.anuncios:
            preview_url = row.get("url")
            if not isinstance(preview_url, str) or urlparse(preview_url).hostname != urlparse(board_url).hostname:
                continue
            try:
                request = Request(preview_url, headers={"User-Agent": "homes-municipio-anuncios/1.0"})
                with urlopen(request, timeout=30) as response:
                    body = response.read(2_000_001)
                    if len(body) > 2_000_000:
                        raise ValueError("preview exceeds bounded response size")
                    charset = response.headers.get_content_charset() or "utf-8"
                attachment = parse_preview_attachment(body.decode(charset, "replace"), preview_url)
                if attachment:
                    row["adjuntos"] = [attachment]
            except Exception:  # noqa: BLE001 - retain rows and mark incomplete on preview gaps
                truncated = True
        result.truncated = truncated
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
