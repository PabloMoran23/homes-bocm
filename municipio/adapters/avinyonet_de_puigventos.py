"""Public AOC e-TAULER reader for Avinyonet de Puigventós."""
from __future__ import annotations

import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS = "1701230008"
API = "https://tauler.seu-e.cat/api"
PAGE_SIZE = 10
MAX_PAGES = 1000


def _request_json(url: str, *, data: bytes | None = None, opener=urlopen) -> dict[str, Any]:
    headers = {"User-Agent": "homes-municipio-avinyonet-de-puigventos/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = Request(url, data=data, headers=headers)
    with opener(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw[:10], fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_notice(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    detail = detail or {}
    doc_id = str(item.get("id_edicte") or detail.get("id_edicte") or "")
    if not doc_id:
        raise ValueError("e-TAULER notice has no id_edicte")
    cats = detail.get("classificacions") or item.get("classificacions") or []
    docs = detail.get("documents") or []
    adjunts = detail.get("adjunts") or []
    files = []
    for doc in docs:
        uuid = doc.get("uuidEdicte") or doc.get("uuidDiligencia")
        if uuid:
            files.append({"url": f"{API}/documents/{uuid}/info?ens={ENS}", "document_id": uuid})
    for attachment in adjunts:
        uuid = attachment.get("uuidDocument") or attachment.get("uuid")
        if uuid:
            files.append({"url": f"{API}/documents/{uuid}/info?ens={ENS}", "document_id": uuid})
    return {
        "id": "aoc-etauler-" + hashlib.sha256(f"{ENS}|{doc_id}".encode()).hexdigest()[:20],
        "fuente": "aoc-etauler", "sede": "tauler.seu-e.cat", "documento_id": doc_id,
        "url": f"{API}/edictes/{doc_id}?ens={ENS}&locale=ca",
        "titulo": detail.get("titol") or item.get("titol") or "",
        "descripcion": detail.get("descripcio") or item.get("descripcio") or "",
        "fecha_publicacion": _iso(item.get("data_publicacio") or detail.get("data_publicacio")),
        "fecha_fin": _iso(item.get("data_retirada") or detail.get("data_retirada")),
        "categoria": [{k: c.get(k) for k in ("concepte", "categoria", "subcategoria") if c.get(k)} for c in cats],
        "procedimiento": None,
        "expediente": None,
        "adjuntos": files,
        "tags": item.get("tags") or detail.get("tags") or [],
    }


class AvinyonetDePuigventosAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.avinyonetdepuigventos.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return self.read_board(board_url)

    @staticmethod
    def read_board(board_url: str, *, fetch: Callable[..., dict[str, Any]] = _request_json,
                   sleep: Callable[[float], None] = time.sleep) -> BoardResult:
        params = {"ens": ENS, "locale": "ca"}
        first_url = f"{API}/edictes?{urlencode(params)}"
        first = fetch(first_url)
        total_pages = int(first.get("totalPages") or 0)
        total = int(first.get("totalEdictes") or 0)
        if total_pages < 0 or total_pages > MAX_PAGES:
            return BoardResult(board_url, [], 0, True)
        rows: dict[str, dict[str, Any]] = {}
        page_results = [first]
        visited = {first_url}
        for page in range(1, total_pages):
            url = f"{API}/edictes?{urlencode({**params, 'page': page})}"
            if url in visited:
                return BoardResult(board_url, list(rows.values()), len(visited), True)
            visited.add(url)
            try:
                sleep(0)
                result = fetch(url)
            except Exception:
                return BoardResult(board_url, list(rows.values()), len(visited) - 1, True)
            if int(result.get("currentPage", page)) != page or not isinstance(result.get("edictes"), list):
                return BoardResult(board_url, list(rows.values()), len(visited), True)
            page_results.append(result)
        if sum(len(p.get("edictes", [])) for p in page_results) < total:
            return BoardResult(board_url, [], len(page_results), True)
        detail_failed = False
        notices = [item for page in page_results for item in page.get("edictes", [])]
        notices_by_id = {str(item.get("id_edicte") or ""): item for item in notices if item.get("id_edicte")}
        def detail_for(doc_id: str) -> tuple[str, dict[str, Any] | None]:
            detail_url = f"{API}/edictes/{doc_id}?{urlencode(params)}"
            return doc_id, fetch(detail_url)
        details: dict[str, dict[str, Any]] = {}
        with ThreadPoolExecutor(max_workers=12) as pool:
            futures = {pool.submit(detail_for, doc_id): doc_id for doc_id in notices_by_id}
            for future in as_completed(futures):
                try:
                    doc_id, detail = future.result()
                    details[doc_id] = detail or {}
                except Exception:
                    detail_failed = True
        for page in page_results:
            for item in page.get("edictes", []):
                doc_id = str(item.get("id_edicte") or "")
                if doc_id in rows:
                    continue
                rows[doc_id] = parse_notice(item, details.get(doc_id))
        return BoardResult(board_url, list(rows.values()), len(page_results), detail_failed)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True); out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
