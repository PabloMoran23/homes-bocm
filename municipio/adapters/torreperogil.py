"""Capture Torreperogil's official notice board and its municipal publication archive."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ARCHIVE_URL = "https://torreperogil.es/ayuntamiento/publicaciones/"
PGOU_URL = "https://torreperogil.es/2021/01/29/pgou-torreperogil/"
DOC_DATE = re.compile(r"(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?!\d)")


def parse_archive(html: str, page_url: str = ARCHIVE_URL) -> list[dict]:
    """Extract document links from the official publication archive page."""
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".entry-content") or soup.select_one("main") or soup
    rows = {}
    for link in content.select("a[href]"):
        title = link.get_text(" ", strip=True)
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if not title or parsed.scheme not in {"http", "https"} or parsed.hostname != "torreperogil.es":
            continue
        if target.rstrip("/") == page_url.rstrip("/"):
            continue
        key = "torreperogil-archivo-" + hashlib.sha256(target.split("#", 1)[0].encode()).hexdigest()[:20]
        found = DOC_DATE.search(title)
        published = None
        if found:
            try:
                published = date(int(found.group(3)), int(found.group(2)), int(found.group(1))).isoformat()
            except ValueError:
                pass
        rows.setdefault(key, {
            "id": key, "fuente": "archivo_municipal", "url": target,
            "titulo": title, "fecha_publicacion": published,
            "archivo_url": page_url,
        })
    return list(rows.values())


class TorreperogilAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        board = read_board(board_url, delay_s=0.4)
        truncated = board.truncated
        rows = {r["id"]: r for r in board.anuncios}
        clicks = board.clicks
        try:
            response = requests.get(ARCHIVE_URL, timeout=30, headers={"User-Agent": "homes-municipio-torreperogil/1.0"})
            response.raise_for_status()
            if urlparse(response.url).hostname != "torreperogil.es":
                raise ValueError("unexpected archive redirect")
            for row in parse_archive(response.text, response.url):
                rows.setdefault(row["id"], row)
        except (requests.RequestException, ValueError):
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks + 1, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(PGOU_URL, timeout=30, headers={"User-Agent": "homes-municipio-torreperogil/1.0"})
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        rows = []
        seen = set()
        for link in soup.select("a[href]"):
            title = link.get_text(" ", strip=True)
            url = urljoin(response.url, link["href"])
            if not title or urlparse(url).hostname != "torreperogil.es" or "/wp-content/uploads/" not in urlparse(url).path:
                continue
            if url in seen:
                continue
            seen.add(url)
            rows.append({"id": "torreperogil-pgou-" + hashlib.sha256(url.encode()).hexdigest()[:20],
                         "municipio": "Torreperogil", "codigo_ine": "23088", "titulo": title,
                         "tipo": "planeamiento_urbanistico", "url": url, "inventory_url": PGOU_URL,
                         "source": "ayuntamiento", "origen": "documentacion_pgou", "publication_ready": False})
        if not rows:
            raise ValueError("No PGOU documents found on official municipal page")
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
