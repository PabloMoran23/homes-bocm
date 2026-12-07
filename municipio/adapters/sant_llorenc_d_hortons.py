"""Public AOC e-TAULER reader for Sant Llorenç d'Hortons."""
from __future__ import annotations

import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=822270005"
API_ROOT = "https://tauler.seu-e.cat/api"
ENS_ID = "822270005"
PAGE_SIZE = 100


def _absolute_document_url(uuid: str) -> str:
    query = urlencode({"ens": ENS_ID})
    return f"{API_ROOT}/documents/{uuid}/info?{query}"


def parse_notice(item: dict[str, Any], board_url: str = BOARD_URL) -> dict[str, Any]:
    """Normalize one unfiltered e-TAULER listing result."""
    source_id = str(item.get("id_edicte") or "").strip()
    if not source_id:
        raise ValueError("e-TAULER item has no id_edicte")
    classifications = item.get("classificacions") or []
    categories = [c for c in classifications if c.get("concepte") == "Matèries"]
    procedures = [c for c in classifications if str(c.get("concepte", "")).casefold() in {"procediment", "procediments"}]
    source_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={source_id}"
    return {
        "id": "aoc-etaule-08222-" + hashlib.sha256(source_id.encode("utf-8")).hexdigest()[:20],
        "fuente": "aoc_e_tauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": source_id,
        "url": source_url,
        "board_url": board_url,
        "titulo": item.get("titol") or "",
        "descripcion": item.get("descripcio") or "",
        "fecha_publicacion": item.get("data_publicacio") or None,
        "fecha_fin": item.get("data_retirada") or None,
        "categoria": "; ".join(dict.fromkeys(c.get("categoria", "") for c in categories if c.get("categoria"))) or None,
        "procedimiento": "; ".join(dict.fromkeys(c.get("subcategoria", "") for c in procedures if c.get("subcategoria"))) or None,
        "clasificaciones_originales": classifications,
        "estado_original": item.get("tags") or [],
        "adjuntos": [],
    }


class SantLlorencDHortonsAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.ajhortons.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read active and historical AOC notices, following every API page."""
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-08222/1.0", "Accept": "application/json"})
        # Initialize the public application session; no authentication is used.
        landing = session.get(board_url, timeout=30)
        landing.raise_for_status()
        endpoint = f"{API_ROOT}/edictes"
        records: dict[str, dict[str, Any]] = {}
        pages = 0
        expected_pages: int | None = None
        expected_total: int | None = None
        truncated = False
        while expected_pages is None or pages < expected_pages:
            params = {"page": pages, "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc",
                      "ens": ENS_ID, "locale": "ca"}
            # state=0 is the public AOC "all" filter (active plus historical).
            try:
                response = session.post(endpoint, params=params,
                                        json={"conceptes": [], "cerca": "", "destacat": None, "state": "0"},
                                        timeout=45)
                response.raise_for_status()
                payload = response.json()
            except (requests.RequestException, ValueError):
                truncated = True
                break
            if not isinstance(payload.get("edictes"), list) or not isinstance(payload.get("totalPages"), int):
                truncated = True
                break
            if expected_pages is None:
                expected_pages = payload["totalPages"]
                expected_total = payload.get("totalEdictes")
            for item in payload["edictes"]:
                row = parse_notice(item, board_url)
                row["url_documento"] = f"{API_ROOT}/edictes/{row['documento_id']}?" + urlencode({"ens": ENS_ID, "locale": "ca"})
                records.setdefault(row["id"], row)
            pages += 1
            if pages > 1000:
                truncated = True
                break
        # Listing API preserves all dates and official taxonomy. Fetch detail
        # pages concurrently to retain available document links without making
        # a long serial request chain across the public archive.
        def hydrate(row: dict[str, Any]) -> None:
            try:
                detail_response = requests.get(row["url_documento"], timeout=30,
                                               headers={"User-Agent": "homes-municipio-08222/1.0", "Accept": "application/json"})
                detail_response.raise_for_status()
                detail = detail_response.json()
                row["adjuntos"] = [
                    {"url": _absolute_document_url(doc["uuidEdicte"]), "uuid": doc["uuidEdicte"]}
                    for doc in detail.get("documents", []) if doc.get("uuidEdicte")
                ] + [
                    {"url": adj["url"], "titulo": adj.get("descripcio")}
                    for adj in detail.get("adjunts", []) if adj.get("url")
                ]
            except (requests.RequestException, ValueError, KeyError):
                row["_detail_failed"] = True

        rows = list(records.values())
        with ThreadPoolExecutor(max_workers=12) as pool:
            futures = [pool.submit(hydrate, row) for row in rows]
            for future in as_completed(futures):
                future.result()
        if any(row.pop("_detail_failed", False) for row in rows):
            truncated = True
        truncated = truncated or pages != (expected_pages or 0) or (
            expected_total is not None and len(rows) != expected_total
        )
        return BoardResult(board_url, rows, pages, truncated)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0,
                "reason": "Planning coverage is in the Generalitat RPUC/MUC registers; no municipal project feed verified"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
