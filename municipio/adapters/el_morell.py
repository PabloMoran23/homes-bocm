"""Reader for the Morell's official AOC e-TAULER municipal notice board."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urljoin

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "4309570005"
API = "https://tauler.seu-e.cat/api"
BOARD = "https://tauler.seu-e.cat/inici.do?idens=4309570005"
PAGE_SIZE = 10


class ElMorellAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture all current and historic records offered by the official e-TAULER."""

    def __init__(self, slug: str = "el-morell", config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://elmorell.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return self._read_anuncios(board_url)

    @staticmethod
    def _read_anuncios(board_url: str, get: Callable[..., Any] = requests.get) -> BoardResult:
        session = requests.Session() if get is requests.get else None
        fetch = session.get if session else get
        rows: dict[str, dict[str, Any]] = {}
        clicks = 0
        truncated = False
        first = fetch(f"{API}/edictes?page=0&ens={ENS_ID}&locale=ca", timeout=30)
        first.raise_for_status()
        payload = first.json()
        total_pages = int(payload.get("totalPages", 0))
        if total_pages < 1 and int(payload.get("totalEdictes", 0)) > 0:
            raise ValueError("e-TAULER returned records without a page count")
        seen_pages: set[int] = set()
        for page in range(total_pages):
            if page == 0:
                current = payload
            else:
                try:
                    response = fetch(f"{API}/edictes?page={page}&ens={ENS_ID}&locale=ca", timeout=30)
                    response.raise_for_status()
                    current = response.json()
                except Exception:
                    truncated = True
                    break
                clicks += 1
            if page in seen_pages:
                truncated = True
                break
            seen_pages.add(page)
            items = current.get("edictes")
            if not isinstance(items, list):
                truncated = True
                break
            for item in items:
                raw_id = str(item.get("id_edicte") or "").strip()
                title = str(item.get("titol") or "").strip()
                if not raw_id or not title:
                    continue
                details_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={raw_id}"
                cats = item.get("classificacions") or []
                categories = [c for c in cats if isinstance(c, dict)]
                rows[f"morell-aoc-{raw_id}"] = {
                    "id": "morell-aoc-" + hashlib.sha256(f"{ENS_ID}:{raw_id}".encode()).hexdigest()[:24],
                    "fuente": "aoc_e_tauler", "sede": "tauler.seu-e.cat", "documento_id": raw_id,
                    "url": details_url, "url_fuente": board_url, "titulo": title,
                    "descripcion": item.get("descripcio"),
                    "fecha_publicacion": item.get("data_publicacio"),
                    "fecha_fin": item.get("data_retirada"),
                    "categoria": "; ".join(str(c.get("categoria") or "") for c in categories if c.get("categoria")),
                    "procedimiento": "; ".join(str(c.get("subcategoria") or "") for c in categories if c.get("subcategoria")),
                    "tags": item.get("tags") or [],
                }
            if len(items) == 0 and page < total_pages:
                truncated = True
                break
        if len(seen_pages) < total_pages:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=clicks, truncated=truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return {"status": "skipped", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
