"""Astudillo adapter; the official notice board is served by Gestiona."""
from __future__ import annotations

from pathlib import Path
from typing import Any
from html.parser import HTMLParser
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


class _DocumentLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        href = attributes.get("href") or attributes.get("src") or ""
        if "/preview/pdf/" in href.lower() and href.lower().endswith(".pdf"):
            self.links.append(href)


class AstudilloAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://astudillo.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Use the shared session aware reader for every current board page."""
        result = read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s", 0.4)),
            user_agent=str(self.config.get("user_agent", "homes-municipio-astudillo/1.0")),
        )
        for notice in result.anuncios:
            try:
                request = Request(notice["url"], headers={"User-Agent": str(
                    self.config.get("user_agent", "homes-municipio-astudillo/1.0")
                )})
                with urlopen(request, timeout=30) as response:
                    page = response.read(1_000_001)
                if len(page) <= 1_000_000:
                    links = _DocumentLinks()
                    links.feed(page.decode("utf-8", errors="replace"))
                    attachments = list(dict.fromkeys(urljoin(notice["url"], link) for link in links.links))
                    if attachments:
                        notice["adjuntos"] = attachments
            except (OSError, KeyError, ValueError):
                # The board entry remains useful when the optional document preview is unavailable.
                continue
        return result

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
