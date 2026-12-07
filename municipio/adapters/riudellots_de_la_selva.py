"""Public municipal notice board adapter for Riudellots de la Selva (AOC e-TAULER)."""
from __future__ import annotations

import hashlib
import json
from typing import Any, Callable
from urllib.parse import urlencode

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_HOST = "https://tauler.seu-e.cat"
BOARD_ID = "1715010007"
BOARD_URL = f"{BOARD_HOST}/inici?idEns={BOARD_ID}"
LIST_API = f"{BOARD_HOST}/api/edictes"
PAGE_SIZE = 25
MAX_PAGES = 100


def _classification_fields(items: Any) -> tuple[list[dict[str, Any]], str | None, str | None]:
    """Keep the board's original classifications and expose their useful labels."""
    if not isinstance(items, list):
        return [], None, None
    clean: list[dict[str, Any]] = []
    category = None
    procedure = None
    for item in items:
        if not isinstance(item, dict):
            continue
        record = {
            key: item.get(key)
            for key in ("concepte", "categoria", "subcategoria", "tipus")
            if item.get(key) is not None
        }
        clean.append(record)
        concept = str(item.get("concepte") or "").casefold()
        if concept in {"matèries", "materies", "matèries específiques"}:
            category = item.get("categoria") or item.get("subcategoria")
        elif concept in {"procediment", "procedure"}:
            procedure = item.get("categoria") or item.get("subcategoria")
    return clean, category, procedure


def parse_listing(payload: dict[str, Any], board_url: str = BOARD_URL) -> list[dict[str, Any]]:
    """Convert one official API page into unfiltered municipal notice records."""
    entries = payload.get("edictes")
    if not isinstance(entries, list):
        raise ValueError("e-TAULER response lacks edictes list")
    result = []
    for item in entries:
        if not isinstance(item, dict) or not item.get("id_edicte"):
            raise ValueError("e-TAULER returned an entry without id_edicte")
        source_id = str(item["id_edicte"])
        classes, category, procedure = _classification_fields(item.get("classificacions"))
        public_id = "aoc-riudellots-" + hashlib.sha256(source_id.encode("utf-8")).hexdigest()[:24]
        result.append({
            "id": public_id,
            "fuente": "aoc_e-tauler",
            "sede": "tauler.seu-e.cat",
            "documento_id": source_id,
            "url": f"{BOARD_HOST}/detall?idEns={BOARD_ID}&idEdicte={source_id}",
            "board_url": board_url,
            "titulo": item.get("titol") or "",
            "descripcion": item.get("descripcio") or "",
            "fecha_publicacion": item.get("data_publicacio") or None,
            "fecha_fin": item.get("data_retirada") or None,
            "categoria": category,
            "procedimiento": procedure,
            "clasificaciones_originales": classes,
            "estado_original": item.get("tags") or [],
            "adjuntos": [],
        })
    return result


class RiudellotsDeLaSelvaAyuntamientoAdapter(AyuntamientoAdapter):
    """Reader for the dedicated AOC municipal board and its public archive."""

    @staticmethod
    def _fetch_json(url: str, *, session: requests.Session, timeout: float) -> dict[str, Any]:
        response = session.get(url, timeout=timeout, headers={"User-Agent": "homes-municipio-riudellots-de-la-selva/1.0"})
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise ValueError(f"Unexpected e-TAULER API response from {url}")
        return payload

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch_json: Callable[..., dict[str, Any]] | None = None,
        timeout: float = 45,
        max_pages: int = MAX_PAGES,
    ) -> BoardResult:
        session = requests.Session()
        fetch = fetch_json or self._fetch_json
        by_id: dict[str, dict[str, Any]] = {}
        visited: set[int] = set()
        truncated = False
        expected_pages: int | None = None
        expected_count: int | None = None

        for page in range(max_pages):
            query = urlencode({
                "ens": self.config.get("board_id", BOARD_ID),
                "locale": "ca",
                "page": page,
                "size": PAGE_SIZE,
                "sort": "dataPublicacioEfectiva,desc",
            })
            url = f"{LIST_API}?{query}"
            try:
                payload = fetch(url, session=session, timeout=timeout)
                current = int(payload["currentPage"])
                total_pages = int(payload["totalPages"])
                total_count = int(payload["totalEdictes"])
                records = parse_listing(payload, board_url)
            except Exception:
                if page == 0:
                    raise
                truncated = True
                break

            if current != page or current in visited:
                truncated = True
                break
            visited.add(current)
            expected_pages, expected_count = total_pages, total_count
            if total_pages < 0 or len(records) > PAGE_SIZE:
                truncated = True
                break
            for record in records:
                by_id.setdefault(record["documento_id"], record)

            if page + 1 >= total_pages:
                break
        else:
            truncated = True

        if expected_pages is not None and len(visited) < expected_pages:
            truncated = True
        if expected_count is not None and len(by_id) < expected_count:
            truncated = True
        if expected_count == 0 and not by_id:
            # An empty board is complete only when the official API explicitly
            # reports both an empty result and no pages.
            truncated = expected_pages not in (0, 1)

        return BoardResult(
            board_url=board_url,
            anuncios=list(by_id.values()),
            clicks=max(0, len(visited) - 1),
            truncated=truncated,
        )

    # This municipality's project and licence feeds are explicitly disabled in
    # its manifest; the abstract portal contract still requires these methods.
    def backfill_licencias(self, out_jsonl):
        raise NotImplementedError("No verified public licence register")

    def update_licencias(self, out_jsonl, state_path):
        raise NotImplementedError("No verified public licence register")

    def backfill_proyectos(self, out_jsonl):
        raise NotImplementedError("No reliable structured planning feed verified")

    def update_proyectos(self, out_jsonl, state_path):
        raise NotImplementedError("No reliable structured planning feed verified")
