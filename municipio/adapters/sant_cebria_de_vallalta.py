"""Adapter for Sant Cebrià de Vallalta's public eAdministration board."""
from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen
import re

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD_URL = "https://santcebriadevallalta.eadministracio.cat/board/"


class SantCebriaDeVallaltaAdapter(AyuntamientoAdapter):
    """Use the shared esPublico Gestiona reader for the complete official board."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://santcebriadevallalta.eadministracio.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        result = read_board(
            board_url,
            user_agent=str(self.config.get("user_agent") or "homes-municipio-sant-cebria-de-vallalta/1.0"),
        )
        user_agent = str(self.config.get("user_agent") or "homes-municipio-sant-cebria-de-vallalta/1.0")
        for row in result.anuncios:
            try:
                request = Request(row["url"], headers={"User-Agent": user_agent})
                with urlopen(request, timeout=30) as response:
                    raw = response.read(2_000_001)
                    if len(raw) > 2_000_000:
                        raise ValueError("document preview exceeds bounded response size")
                    page = raw.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
                row["adjuntos"] = self.parse_attachments(page, row["url"])
            except Exception:  # noqa: BLE001 - preserve notice but flag a detail-page gap
                result.truncated = True
        return result

    @staticmethod
    def parse_attachments(page: str, document_url: str) -> list[dict[str, str]]:
        paths = re.findall(r'(?:src|href)=["\']([^"\']*(?:/preview/pdf/|\.pdf(?:\?|$))[^"\']*)', page, re.I)
        urls = list(dict.fromkeys(urljoin(document_url, path.replace("&amp;", "&")) for path in paths))
        return [{"url": url, "titulo": "Document PDF"} for url in urls]

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
