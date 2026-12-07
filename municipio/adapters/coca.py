"""Coca municipal notices from its Gestiona board and exposed board archives."""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ROOT = "https://coca.sedelectronica.es/"
SITEMAP = urljoin(ROOT, "sitemap.0")


class _BoardLinks(HTMLParser):
    """Collect category boards exposed by the official public site map."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        href = dict(attrs).get("href")
        if href:
            self.hrefs.append(href)


def category_board_urls(sitemap_html: str, sitemap_url: str = SITEMAP) -> list[str]:
    """Return same-origin board category links exposed by the official sitemap."""
    parser = _BoardLinks()
    parser.feed(sitemap_html)
    found = {ROOT.rstrip("/") + "/board/"}
    expected_host = urlparse(ROOT).netloc
    for href in parser.hrefs:
        target = urljoin(sitemap_url, href)
        parsed = urlparse(target)
        if parsed.scheme != "https" or parsed.netloc != expected_host:
            continue
        if parsed.path.startswith("/board/") and parsed.path.rstrip("/") != "/board":
            found.add(target.split("#", 1)[0])
    return sorted(found)


class CocaAyuntamientoAdapter(AyuntamientoAdapter):
    """Adapter for the municipal catalogue and its public category archives.

    The official map exposes category board pages (Anuncios, Bandos, Empleo,
    Normativa, Presupuesto, Urbanismo, and others). Each is read through the
    shared Gestiona reader so its Wicket pagination and stable document IDs are
    retained. The generic board is included as well; duplicates are removed.
    """

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or ROOT.rstrip("/"))

    def read_anuncios(self, board_url: str) -> BoardResult:
        root = board_url.rstrip("/") + "/"
        sitemap_url = urljoin(root, "../sitemap.0")
        sitemap_error = False
        try:
            response = requests.get(
                sitemap_url,
                timeout=30,
                headers={"User-Agent": self.config.get("user_agent", "homes-municipio-coca/1.0")},
            )
            response.raise_for_status()
            sitemap_html = response.text
            category_urls = category_board_urls(sitemap_html, sitemap_url)
        except Exception:  # Keep the general list; mark omitted category pages as a gap.
            category_urls = [root]
            sitemap_error = True

        records: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = sitemap_error
        for source_url in category_urls:
            try:
                result = read_board(
                    source_url,
                    delay_s=float(self.config.get("request_delay_s", 0.4)),
                    user_agent=self.config.get("user_agent", "homes-municipio-coca/1.0"),
                )
            except Exception:
                truncated = True
                continue
            clicks += result.clicks
            truncated = truncated or result.truncated
            for record in result.anuncios:
                record.setdefault("source_list_url", source_url)
                records.setdefault(record["id"], record)
        return BoardResult(
            board_url=board_url,
            anuncios=list(records.values()),
            clicks=clicks,
            truncated=truncated,
        )

    @staticmethod
    def _disabled(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified municipal planning inventory/feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
