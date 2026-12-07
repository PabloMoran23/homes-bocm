"""Public AOC e-TAULER reader for l'Aleixar."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "4300750006"
PUBLIC_BOARD = "https://tauler.seu-e.cat/inici?idEns=4300750006"
API = "https://tauler.seu-e.cat/api"
PAGE_SIZE = 25


def _record(item: dict[str, Any]) -> dict[str, Any]:
    raw_id = str(item.get("id_edicte") or "")
    if not raw_id:
        raise ValueError("e-TAULER notice missing id_edicte")
    title = str(item.get("titol") or "").strip()
    detail = f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={raw_id}"
    classes = item.get("classificacions") or []
    categories = []
    procedures = []
    for entry in classes:
        if entry.get("categoria"):
            categories.append(str(entry["categoria"]))
        if entry.get("subcategoria"):
            procedures.append(str(entry["subcategoria"]))
    tags = item.get("tags") or []
    record: dict[str, Any] = {
        "id": "aleixar-etauler-" + hashlib.sha256(f"{ENS}:{raw_id}".encode()).hexdigest()[:20],
        "fuente": "aoc_etauler",
        "documento_id": raw_id,
        "url": detail,
        "url_fuente": PUBLIC_BOARD,
        "titulo": title,
        "descripcion": item.get("descripcio"),
        "fecha_publicacion": item.get("data_publicacio") or None,
        "fecha_fin": item.get("data_retirada") or None,
        "categoria": "; ".join(dict.fromkeys(categories)) or None,
        "procedimiento": "; ".join(dict.fromkeys(procedures)) or None,
        "categoria_original": classes,
        "estado_original": tags,
    }
    return record


class LAleixarAyuntamientoAdapter(AyuntamientoAdapter):
    """Captures active and historical notices from the complete municipal board."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.aleixar.altanet.org")

    @staticmethod
    def parse_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
        items = payload.get("edictes")
        if not isinstance(items, list) or not isinstance(payload.get("totalEdictes"), int):
            raise ValueError("Unexpected e-TAULER list response")
        return [_record(item) for item in items], payload["totalEdictes"]

    def read_anuncios(self, board_url: str) -> BoardResult:
        fetch: Callable[..., requests.Response] = self.config.get("request_get", requests.get)
        post: Callable[..., requests.Response] = self.config.get("request_post", requests.post)
        timeout = float(self.config.get("timeout", 30))
        page_size = int(self.config.get("page_size", PAGE_SIZE))
        max_pages = int(self.config.get("max_pages", 500))
        rows: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        # State 0 is the board's default all-notices view; state 1 explicitly
        # requests active notices. Union both, retaining historic archive rows.
        for state in ("0", "1"):
            first_total: int | None = None
            page = 0
            while page < max_pages:
                query = urlencode({"page": page, "size": page_size,
                                   "sort": "dataPublicacioEfectiva,desc", "ens": ENS, "locale": "ca"})
                try:
                    response = post(f"{API}/edictes?{query}", json={"state": state}, timeout=timeout)
                    response.raise_for_status()
                    batch, total = self.parse_page(response.json())
                except Exception:
                    if not rows:
                        raise
                    truncated = True
                    break
                pages += 1
                if first_total is None:
                    first_total = total
                if not batch and page * page_size < total:
                    truncated = True
                    break
                for row in batch:
                    rows.setdefault(row["id"], row)
                if (page + 1) * page_size >= total:
                    break
                page += 1
            else:
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=pages, truncated=truncated)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
