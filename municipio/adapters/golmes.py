"""Public capture of Golmés' AOC e-TAULER and disabled planning endpoints."""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "2509970005"
BOARD_URL = f"https://tauler.seu-e.cat/inici?idEns={ENS_ID}"
API_BASE = "https://tauler.seu-e.cat/api"
PAGE_SIZE = 25
MAX_PAGES_PER_STATE = 1000
USER_AGENT = "homes-municipio-golmes/1.0"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    # datetime.strptime belongs to datetime, while date supports fromisoformat.
    try:
        return date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        return None


def _default_json(url: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = None if data is None else json.dumps(data).encode("utf-8")
    request = Request(url, data=payload, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        **({"Content-Type": "application/json"} if payload else {}),
    })
    with urlopen(request, timeout=30) as response:
        raw = response.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("e-TAULER response exceeded 2 MB")
    result = json.loads(raw.decode("utf-8"))
    if not isinstance(result, dict):
        raise ValueError("Unexpected e-TAULER response")
    return result


def _query(state: str, page: int) -> tuple[str, dict[str, Any]]:
    params = urlencode({
        "page": page,
        "size": PAGE_SIZE,
        "sort": "dataPublicacioEfectiva,desc",
        "ens": ENS_ID,
        "locale": "ca",
    })
    # State 1 and 2 are the board's own active and historic lists. No subject,
    # category, keyword, or date filters are applied.
    return f"{API_BASE}/edictes?{params}", {
        "conceptes": [], "cerca": "", "destacat": None, "state": state,
    }


def _detail_url(doc_id: str) -> str:
    return f"https://tauler.seu-e.cat/{ENS_ID}/detall/{doc_id}"


def _attachment_links(detail: dict[str, Any]) -> list[dict[str, Any]]:
    links: list[dict[str, Any]] = []
    for field in ("documents", "adjunts"):
        values = detail.get(field) or []
        if not isinstance(values, list):
            continue
        for value in values:
            if not isinstance(value, dict):
                continue
            # The public document info API resolves to the AOC hosted file.
            # Keep the stable resolver URL as well as a returned signed URL.
            uuids = [value.get(k) for k in ("uuidEdicte", "uuidDiligencia", "uuidDocument")]
            for uuid in filter(None, uuids):
                resolver = f"{API_BASE}/documents/{uuid}/info?ens={ENS_ID}"
                links.append({"url": resolver, "uuid": str(uuid)})
    return links


def _read_board(
    board_url: str,
    fetch_json: Callable[[str, dict[str, Any] | None], dict[str, Any]] = _default_json,
) -> BoardResult:
    records: dict[str, dict[str, Any]] = {}
    pages_visited = 0
    truncated = False
    for state in ("1", "2"):
        url, body = _query(state, 0)
        try:
            first = fetch_json(url, body)
        except Exception as exc:
            raise RuntimeError(f"No se pudo leer el listado {state} de {BOARD_URL}: {exc}") from exc
        total_pages = first.get("totalPages")
        try:
            total_pages = int(total_pages)
        except (TypeError, ValueError):
            raise ValueError("e-TAULER response has no valid totalPages")
        if total_pages < 0:
            raise ValueError("e-TAULER returned a negative page count")
        if total_pages > MAX_PAGES_PER_STATE:
            total_pages = MAX_PAGES_PER_STATE
            truncated = True
        for page in range(total_pages):
            try:
                if page == 0:
                    result = first
                else:
                    page_url, page_body = _query(state, page)
                    result = fetch_json(page_url, page_body)
                pages_visited += 1
                rows = result.get("edictes")
                if not isinstance(rows, list):
                    truncated = True
                    break
                for item in rows:
                    if not isinstance(item, dict) or not item.get("id_edicte"):
                        truncated = True
                        continue
                    doc_id = str(item["id_edicte"])
                    record = records.setdefault(doc_id, {
                        "id": f"golmes-etauler-{ENS_ID}-{doc_id}",
                        "fuente": "aoc_e-tauler",
                        "ens_id": ENS_ID,
                        "documento_id": doc_id,
                        "url": _detail_url(doc_id),
                        "url_fuente": _detail_url(doc_id),
                        "titulo": str(item.get("titol") or ""),
                        "descripcion": item.get("descripcio"),
                        "fecha_publicacion": _iso(item.get("data_publicacio")),
                        "fecha_fin": _iso(item.get("data_retirada")),
                        "categoria": item.get("classificacions") or [],
                        "clasificaciones_originales": item.get("classificacions") or [],
                        "etiquetas_originales": item.get("tags") or [],
                        "procedimiento": None,
                        "estado_tablero": state,
                    })
                    record.setdefault("etiquetas_originales", item.get("tags") or [])
            except Exception:
                truncated = True
                break

    # The detail API exposes expediente references and attachment identifiers.
    # A failed detail is a coverage gap, while the list entry is still retained.
    def get_detail(doc_id: str) -> tuple[str, dict[str, Any] | None]:
        detail_url = f"{API_BASE}/edictes/{doc_id}?ens={ENS_ID}&locale=ca"
        try:
            return doc_id, fetch_json(detail_url, None)
        except Exception:
            return doc_id, None

    with ThreadPoolExecutor(max_workers=8) as pool:
        details = pool.map(get_detail, records)
        for doc_id, detail in details:
            record = records[doc_id]
            if detail is None:
                record["url_adjunto"] = []
                truncated = True
                continue
            try:
                refs = detail.get("referencies") or []
                if refs:
                    record["expediente"] = refs
                record["documentos"] = detail.get("documents") or []
                record["adjunts"] = detail.get("adjunts") or []
                record["url_adjunto"] = _attachment_links(detail)
                if detail.get("descripcio"):
                    record["descripcion"] = detail["descripcio"]
            except Exception:
                record["url_adjunto"] = []
                truncated = True
    return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=pages_visited, truncated=truncated)


class GolmesAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.golmes.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return _read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No hi ha un registre fiable i complet de projectes urbanístics; la pàgina municipal només enllaça documents aïllats."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No s'ha verificat un registre públic de llicències concedides."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
