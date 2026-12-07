"""Oliana's AOC e-TAULER reader and disabled planning/licence outputs."""
from __future__ import annotations

import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://tauler.seu-e.cat/inici?idEns=2514970005"
API = "https://tauler.seu-e.cat/api"
ENS = "2514970005"
PAGE_SIZE = 25
MAX_PAGES = 100


def _http_json(url: str, *, data: bytes | None = None, timeout: int = 30) -> Any:
    headers = {"User-Agent": "homes-municipio-oliana/1.0", "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = Request(url, data=data, headers=headers)
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read(4_000_001).decode("utf-8"))


def _endpoint(page: int, state: str) -> str:
    query = urlencode({
        "page": page,
        "size": PAGE_SIZE,
        "sort": "dataPublicacioEfectiva,desc",
        "ens": ENS,
        "locale": "ca",
    })
    return f"{API}/edictes?{query}"


def _date(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            from datetime import datetime
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _class_fields(raw: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    categories = [
        f"{c.get('concepte')}: {c.get('categoria')}" +
        (f" / {c['subcategoria']}" if c.get("subcategoria") else "")
        for c in raw if c.get("categoria")
    ]
    origin = next((c for c in raw if c.get("concepte", "").lower() == "procedència"), None)
    procedure = None
    if origin:
        procedure = origin.get("categoria")
        if origin.get("subcategoria"):
            procedure = f"{procedure} / {origin['subcategoria']}"
    return "; ".join(categories) or None, procedure


def parse_notice(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Convert one AOC notice while preserving its raw taxonomy and dates."""
    detail = detail or {}
    notice_id = str(item.get("id_edicte") or "").strip()
    if not notice_id:
        raise ValueError("e-TAULER notice without id_edicte")
    classifications = detail.get("classificacions") or item.get("classificacions") or []
    categoria, procedimiento = _class_fields(classifications)
    detail_url = f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={notice_id}"
    attachments = []
    for attachment in detail.get("adjunts", []) or []:
        if attachment.get("url"):
            attachments.append({"titulo": attachment.get("descripcio") or "Adjunt", "url": attachment["url"]})
    # This stable official endpoint returns the evidence document(s) for the notice.
    documents = detail.get("documents", []) or []
    if documents:
        attachments.append({
            "titulo": "Documentació oficial de l'anunci",
            "url": f"{API}/edictes/{notice_id}/evidencia?ens={ENS}",
        })
    for reference in detail.get("referencies", []) or []:
        if reference.get("url"):
            attachments.append({"titulo": reference.get("descripcio") or "Referència", "url": reference["url"]})
    return {
        "id": "oliana-etauler-" + hashlib.sha256(f"{ENS}|{notice_id}".encode()).hexdigest()[:20],
        "fuente": "etauler_aoc",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": detail_url,
        "url_fuente": BOARD,
        "url_evidencia": f"{API}/edictes/{notice_id}/evidencia?ens={ENS}" if documents else None,
        "titulo": item.get("titol") or detail.get("titol") or "",
        "descripcion": item.get("descripcio") or detail.get("descripcio"),
        "fecha_publicacion": _date(item.get("data_publicacio") or detail.get("data_publicacio")),
        "fecha_fin": _date(item.get("data_retirada") or detail.get("data_retirada")),
        "categoria": categoria,
        "procedimiento": procedimiento,
        "clasificaciones_originales": classifications,
        "estado_original": item.get("tags") or detail.get("tags") or [],
        "adjuntos": attachments,
        "referencias": detail.get("referencies", []) or [],
        "documentos": documents,
        "esmena": detail.get("esmena"),
        "esmenat": detail.get("esmenat"),
    }


def read_board(
    board_url: str = BOARD,
    *,
    fetch_json: Callable[..., Any] = _http_json,
    sleep: Callable[[float], None] = time.sleep,
    delay_s: float = 0.05,
    max_pages: int = MAX_PAGES,
) -> BoardResult:
    """Read active and historical AOC pages; never filters by subject or date."""
    if "tauler.seu-e.cat" not in board_url and "tauler.seu.cat" not in board_url:
        raise ValueError(f"Unexpected Oliana board URL: {board_url}")
    rows: dict[str, dict[str, Any]] = {}
    pages_visited = 0
    truncated = False
    for state in ("1", "2"):  # AOC: 1=active, 2=historic
        first: dict[str, Any] | None = None
        for page in range(max_pages):
            if pages_visited:
                sleep(delay_s)
            try:
                listing = fetch_json(
                    _endpoint(page, state),
                    data=json.dumps({"conceptes": [], "cerca": "", "destacat": None, "state": state}).encode(),
                )
            except Exception:
                truncated = True
                break
            pages_visited += 1
            if first is None:
                first = listing
                total_pages = int(listing.get("totalPages", 0))
                if total_pages < 1 and int(listing.get("totalEdictes", 0)) != 0:
                    truncated = True
                    break
                if total_pages > max_pages:
                    truncated = True
                    total_pages = max_pages
            items = listing.get("edictes")
            if not isinstance(items, list):
                truncated = True
                break
            pending = []
            for item in items:
                notice_id = str(item.get("id_edicte") or "")
                if not notice_id:
                    truncated = True
                    continue
                if notice_id in rows:
                    continue
                pending.append((notice_id, item))
            # Details expose attachments and amendment links; bounded concurrency keeps
            # the full public archive practical to read without changing source order.
            with ThreadPoolExecutor(max_workers=12) as pool:
                futures = {
                    pool.submit(fetch_json, f"{API}/edictes/{notice_id}?ens={ENS}&locale=ca"): (notice_id, item)
                    for notice_id, item in pending
                }
                completed = {}
                for future in as_completed(futures):
                    notice_id, item = futures[future]
                    try:
                        completed[notice_id] = (item, future.result())
                    except Exception:
                        completed[notice_id] = (item, None)
                        truncated = True
            for notice_id, item in pending:
                detail = completed[notice_id][1]
                rows[notice_id] = parse_notice(item, detail) if detail is not None else parse_notice(item)
            if first is not None and page + 1 >= min(int(first.get("totalPages", 0)), max_pages):
                break
        else:
            truncated = True
    return BoardResult(board_url=BOARD, anuncios=list(rows.values()), clicks=pages_visited, truncated=truncated)


class OlianaAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def _empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un feed estructurado de proyectos urbanísticos."}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
