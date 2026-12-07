"""Read all official Gestiona board lists exposed by Iznalloz's sitemap."""
import hashlib
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BASE_URL = "https://iznalloz.sedelectronica.es"
SITEMAP_URL = BASE_URL + "/sitemap.0"
USER_AGENT = "homes-municipio-iznalloz/1.0"


class IznallozAyuntamientoAdapter(AyuntamientoAdapter):
    """The notices are read by the shared Gestiona reader.

    The official BOJA publication of the historical PGOU is not a live
    municipal planning inventory. No project or licence feed is asserted here.
    """

    @classmethod
    def discover_board_urls(cls, sitemap_html: str, sitemap_url: str = SITEMAP_URL) -> list[str]:
        """Return the main board and every public category board in the sitemap."""
        soup = BeautifulSoup(sitemap_html, "html.parser")
        urls = {BASE_URL + "/board/"}
        for anchor in soup.select("a[href]"):
            target = urljoin(sitemap_url, anchor["href"])
            parsed = urlparse(target)
            if parsed.scheme == "https" and parsed.hostname == urlparse(BASE_URL).hostname:
                if parsed.path.rstrip("/") == "/board" or parsed.path.startswith("/board/"):
                    canonical_path = parsed.path.rstrip("/")
                    canonical_path = canonical_path + "/" if canonical_path == "/board" else canonical_path
                    urls.add(f"{parsed.scheme}://{parsed.netloc}{canonical_path}")
        return sorted(urls)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union every sitemap-exposed official board using the shared reader."""
        response = requests.get(SITEMAP_URL, timeout=30, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        urls = self.discover_board_urls(response.text, response.url)
        if board_url not in urls:
            urls.insert(0, board_url)
        by_id = {}
        clicks = 0
        truncated = False
        succeeded = 0
        failures = []
        for url in urls:
            try:
                result = read_board(url)
            except Exception as exc:  # Keep successful lists while exposing every gap.
                truncated = True
                failures.append(f"{url}: {type(exc).__name__}")
                continue
            succeeded += 1
            clicks += result.clicks
            truncated = truncated or result.truncated
            for record in result.anuncios:
                by_id.setdefault(record["id"], record)
        if not succeeded:
            raise RuntimeError("No se pudo leer ningún tablón oficial: " + "; ".join(failures))
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified live planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
