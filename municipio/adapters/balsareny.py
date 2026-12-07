"""Public AOC e-Tauler reader for the Ajuntament de Balsareny."""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=801800000"
API_BASE = "https://tauler.seu-e.cat/api"
ENSE_ID = "801800000"
USER_AGENT = "homes-municipio-balsareny/1.0"
PAGE_SIZE = 10
MAX_PAGES = 1000


def _get_json(url: str, *, timeout: float = 35) -> dict[str, Any]:
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(req, timeout=timeout) as response:
        value = json.loads(response.read().decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return value


def _fetch_with_retry(fetch_json: Callable[[str], dict[str, Any]], url: str, attempts: int = 3) -> dict[str, Any]:
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            return fetch_json(url)
        except HTTPError as exc:
            last_error = exc
            if exc.code in (403, 404) or attempt + 1 == attempts:
                raise
        except Exception as exc:
            last_error = exc
            if attempt + 1 == attempts:
                raise
        time.sleep(0.5 * (attempt + 1))
    assert last_error is not None
    raise last_error


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for pattern in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            from datetime import datetime

            return datetime.strptime(raw[:10], pattern).date().isoformat()
        except ValueError:
            pass
    return None


def _classification_fields(items: Any) -> tuple[str | None, str | None, str | None]:
    if not isinstance(items, list):
        return None, None, None
    categories: list[str] = []
    origins: list[str] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        concept = str(item.get("concepte") or "").casefold()
        category = str(item.get("categoria") or "").strip()
        subcategory = str(item.get("subcategoria") or "").strip()
        if "matèri" in concept or "materi" in concept:
            if category and category not in categories:
                categories.append(category)
            if subcategory and subcategory not in categories:
                categories.append(subcategory)
        elif "procedèn" in concept or "proceden" in concept:
            value = " / ".join(part for part in (category, subcategory) if part)
            if value and value not in origins:
                origins.append(value)
    return "; ".join(categories) or None, "; ".join(origins) or None, None


def parse_notice(listing: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize an e-Tauler listing and optional detail response."""
    detail = detail or {}
    notice_id = str(listing.get("id_edicte") or detail.get("id_edicte") or "").strip()
    title = str(listing.get("titol") or detail.get("titol") or "").strip()
    if not notice_id or not title:
        raise ValueError("e-Tauler record lacks id_edicte or titol")
    classifications = detail.get("classificacions") or listing.get("classificacions")
    category, origin, _ = _classification_fields(classifications)
    docs = []
    for item in detail.get("documents") or []:
        if not isinstance(item, dict):
            continue
        for key in ("uuidEdicte", "uuidDiligencia"):
            doc_id = item.get(key)
            if doc_id:
                docs.append({
                    "id": str(doc_id),
                    "url": f"{API_BASE}/documents/{doc_id}/info?ens={ENSE_ID}",
                })
    for item in detail.get("adjunts") or []:
        if not isinstance(item, dict):
            continue
        doc_id = item.get("uuid") or item.get("uuidDocument") or item.get("uuidAdjunt")
        if doc_id:
            docs.append({
                "id": str(doc_id),
                "url": f"{API_BASE}/documents/{doc_id}/info?ens={ENSE_ID}",
            })
    docs = list({doc["id"]: doc for doc in docs}.values())
    date_published = _iso_date(listing.get("data_publicacio") or detail.get("data_publicacio"))
    date_end = _iso_date(listing.get("data_retirada") or detail.get("data_retirada"))
    return {
        "id": f"etauler-{ENSE_ID}-{notice_id}",
        "fuente": "aoc_etauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": f"https://tauler.seu-e.cat/detall?idEns={ENSE_ID}&idEdicte={notice_id}",
        "titulo": title,
        "descripcion": str(detail.get("descripcio") or listing.get("descripcio") or "").strip() or None,
        "fecha_publicacion": date_published,
        "fecha_fin": date_end,
        "categoria": category,
        "procedimiento": None,
        "procedencia": origin,
        "clasificaciones": classifications if isinstance(classifications, list) else [],
        "estado": "; ".join(str(tag) for tag in (detail.get("tags") or listing.get("tags") or [])) or None,
        "adjuntos": docs,
    }


def _board_identity(board_url: str) -> str:
    parsed = urlparse(board_url)
    query = parse_qs(parsed.query)
    ens = (query.get("idEns") or query.get("ens") or [None])[0]
    if not ens:
        raise ValueError(f"Balsareny e-Tauler URL has no idEns: {board_url}")
    if ens != ENSE_ID:
        raise ValueError(f"Unexpected e-Tauler idEns {ens!r}; expected {ENSE_ID}")
    return ens


def read_etauler(
    board_url: str,
    *,
    fetch_json: Callable[[str], dict[str, Any]] = _get_json,
    page_size: int = PAGE_SIZE,
    max_pages: int = MAX_PAGES,
) -> BoardResult:
    """Fetch every unfiltered active and historical page plus public details."""
    ens = _board_identity(board_url)
    rows: dict[str, dict[str, Any]] = {}
    visited = 0
    truncated = False
    total_pages: int | None = None
    for page in range(max_pages):
        query = urlencode({"page": page, "size": page_size, "ens": ens, "locale": "ca"})
        try:
            result = _fetch_with_retry(fetch_json, f"{API_BASE}/edictes?{query}")
        except Exception:
            if page == 0:
                raise
            truncated = True
            break
        visited += 1
        listings = result.get("edictes")
        if not isinstance(listings, list):
            if page == 0:
                raise ValueError("e-Tauler response has no edictes list")
            truncated = True
            break
        if page == 0:
            try:
                total_pages = int(result.get("totalPages"))
            except (TypeError, ValueError):
                total_pages = None
            if total_pages is None:
                truncated = True
                break
        if int(result.get("currentPage", page)) != page:
            truncated = True
            break
        detail_jobs = {}
        with ThreadPoolExecutor(max_workers=8) as pool:
            for listing in listings:
                if not isinstance(listing, dict):
                    truncated = True
                    continue
                notice_id = str(listing.get("id_edicte") or "").strip()
                if not notice_id:
                    truncated = True
                    continue
                detail_url = f"{API_BASE}/edictes/{notice_id}?ens={ens}&locale=ca"
                detail_jobs[pool.submit(_fetch_with_retry, fetch_json, detail_url)] = (listing, notice_id)
            detail_results = {}
            for future in as_completed(detail_jobs):
                listing, notice_id = detail_jobs[future]
                try:
                    detail_results[notice_id] = (listing, future.result())
                except Exception:
                    detail_results[notice_id] = (listing, None)
        for listing in listings:
            if not isinstance(listing, dict):
                continue
            notice_id = str(listing.get("id_edicte") or "").strip()
            if not notice_id:
                continue
            _, detail = detail_results.get(notice_id, (listing, None))
            try:
                row = parse_notice(listing, detail)
            except Exception:
                if detail is not None:
                    try:
                        row = parse_notice(listing)
                    except Exception:
                        truncated = True
                        continue
                else:
                    truncated = True
                    continue
            if detail is None:
                truncated = True
            rows.setdefault(row["id"], row)
        if total_pages is not None and page + 1 >= total_pages:
            break
        if not listings:
            truncated = True
            break
        time.sleep(0.05)
    else:
        truncated = True
    if total_pages is not None and visited < total_pages:
        truncated = True
    return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=visited, truncated=truncated)


class BalsarenyAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_etauler(board_url)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
