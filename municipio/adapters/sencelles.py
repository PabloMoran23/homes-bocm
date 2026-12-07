"""Official Sencelles notices and planning-source status."""
from __future__ import annotations

import hashlib
import json
from posixpath import basename
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BANS_URL = "https://www.sencelles.cat/bans/"
BORSA_URL = "https://www.sencelles.cat/borsa-de-treball/"
OFFICIAL_HOST = "www.sencelles.cat"
USER_AGENT = "homes-municipio-sencelles/1.0"


def parse_archive(document: str, page_url: str, category: str) -> list[dict[str, Any]]:
    """Return every public HTTP(S) link exposed by a dedicated municipal archive."""
    soup = BeautifulSoup(document, "html.parser")
    main = soup.find("main")
    if main is None:
        raise ValueError(f"Municipal archive has no main content: {page_url}")
    rows: dict[str, dict[str, Any]] = {}
    for anchor in main.select("a[href]"):
        target = urljoin(page_url, anchor["href"])
        parts = urlparse(target)
        if parts.scheme not in {"http", "https"}:
            continue
        title = " ".join(anchor.get_text(" ", strip=True).split())
        title = title or str(anchor.get("title") or "").strip()
        if not title:
            image = anchor.find("img", alt=True)
            title = str(image.get("alt") or "").strip() if image else ""
        if not title:
            title = basename(parts.path.rstrip("/")) or parts.netloc
        canonical = target.split("#", 1)[0]
        source_key = "bans" if category == "Bans i Edictes" else "borsa"
        key = "sencelles-publication-" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:20]
        rows.setdefault(key, {
            "id": key,
            "fuente": f"sencelles_{source_key}",
            "url": canonical,
            "titulo": title,
            "categoria": category,
            "url_listado": page_url,
        })
    if not rows:
        raise ValueError(f"Municipal archive exposed no publication links: {page_url}")
    return list(rows.values())


class SencellesAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        """Combine the shared Gestiona reader and the full municipal archive."""
        board = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
        archive_truncated = False
        archive = []
        for url, category in ((BANS_URL, "Bans i Edictes"), (BORSA_URL, "Borsa de Treball")):
            try:
                response = requests.get(
                    url, timeout=30,
                    headers={"User-Agent": self.config.get("user_agent", USER_AGENT)},
                )
                response.raise_for_status()
                if urlparse(response.url).hostname != OFFICIAL_HOST:
                    raise ValueError(f"Unexpected archive redirect: {response.url}")
                archive.extend(parse_archive(response.text, response.url, category))
            except Exception:
                # Keep records from accessible sources while marking this capture incomplete.
                archive_truncated = True
        union: dict[str, dict[str, Any]] = {}
        for row in [*board.anuncios, *archive]:
            union.setdefault(str(row["id"]), row)
        return BoardResult(
            board_url=board_url,
            anuncios=list(union.values()),
            clicks=board.clicks,
            truncated=board.truncated or archive_truncated,
        )

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No verified current planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
