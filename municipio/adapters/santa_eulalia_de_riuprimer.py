"""Public e-TAULER reader for Santa Eulàlia de Riuprimer."""
from __future__ import annotations

import hashlib
import json
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BASE = "https://tauler.seu-e.cat"
BOARD_ID = "824760009"
PAGE_SIZE = 10
MAX_PAGES = 1000


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _board_id(board_url: str) -> str:
    value = urllib.parse.parse_qs(urllib.parse.urlparse(board_url).query).get("idEns", [BOARD_ID])[0]
    if not value.isdigit():
        raise ValueError(f"Invalid e-TAULER entity id in {board_url}")
    return value


def _fetch_json(url: str, *, data: bytes | None = None, user_agent: str = "homes-municipio/1.0") -> Any:
    headers = {"User-Agent": user_agent, "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    with urllib.request.urlopen(request, timeout=40) as response:
        if response.status != 200:
            raise OSError(f"HTTP {response.status} for {url}")
        payload = response.read(4_000_001)
    if len(payload) > 4_000_000:
        raise ValueError(f"Response exceeded 4 MB: {url}")
    return json.loads(payload.decode("utf-8"))


def _category_fields(classifications: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    categories = [
        " / ".join(str(c[k]).strip() for k in ("categoria", "subcategoria") if c.get(k))
        for c in classifications
        if c.get("categoria") or c.get("subcategoria")
    ]
    unique = list(dict.fromkeys(categories))
    procedure = [
        str(c.get("subcategoria")).strip()
        for c in classifications
        if c.get("concepte") == "Procediments" and c.get("subcategoria")
    ]
    return ("; ".join(unique) or None, "; ".join(dict.fromkeys(procedure)) or None)


def _notice(item: dict[str, Any], detail: dict[str, Any] | None, board_id: str) -> dict[str, Any]:
    full = detail or {}
    classifications = full.get("classificacions") or item.get("classificacions") or []
    category, procedure = _category_fields(classifications)
    notice_id = str(full.get("id_edicte") or item.get("id_edicte") or "")
    source_url = f"{BASE}/detall?idEns={board_id}&idEdicte={urllib.parse.quote(notice_id)}"
    docs = full.get("documents") or []
    attachments = []
    for doc in docs:
        uuid = doc.get("uuidEdicte")
        if uuid:
            attachments.append({
                "tipo": "documento publicado",
                "url": f"{BASE}/api/documents/{urllib.parse.quote(str(uuid))}/info?ens={board_id}",
                "documento_id": str(uuid),
            })
        diligence = doc.get("uuidDiligencia")
        if diligence:
            attachments.append({
                "tipo": "diligencia de publicación",
                "url": f"{BASE}/api/documents/{urllib.parse.quote(str(diligence))}/info?ens={board_id}",
                "documento_id": str(diligence),
            })
    attachments.extend(full.get("adjunts") or [])
    refs = full.get("referencies") or []
    title = str(full.get("titol") or item.get("titol") or "").strip()
    identity = f"{board_id}:{notice_id}"
    return {
        "id": "etauler-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
        "fuente": "etauler_seu_e",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": source_url,
        "titulo": title,
        "descripcion": full.get("descripcio") or item.get("descripcio"),
        "fecha_publicacion": _iso(full.get("data_publicacio") or item.get("data_publicacio")),
        "fecha_fin": _iso(full.get("data_retirada") or item.get("data_retirada")),
        "categoria": category,
        "categorias_originales": classifications,
        "procedimiento": procedure,
        "referencias": refs,
        "adjuntos": attachments,
        "estado_origen": full.get("tags") or item.get("tags") or [],
        "id_edicte": notice_id,
    }


class SantaEulaliaDeRiuprimerAdapter(AyuntamientoAdapter):
    """Capture the full current and historical municipal e-TAULER list."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.santaeulaliariuprimer.cat")
        self.user_agent = str(self.config.get("user_agent") or "homes-municipio-santa-eulalia-de-riuprimer/1.0")

    def read_anuncios(
        self,
        board_url: str,
        *,
        fetch_json: Callable[..., Any] = _fetch_json,
        max_pages: int = MAX_PAGES,
        evidence_dir: str | Path | None = None,
    ) -> BoardResult:
        entity = _board_id(board_url)
        ev_dir = Path(evidence_dir or self.config.get("evidence_dir")) if (evidence_dir or self.config.get("evidence_dir")) else None
        if ev_dir:
            ev_dir.mkdir(parents=True, exist_ok=True)
        query = urllib.parse.urlencode({"ens": entity, "locale": "ca"})
        body = json.dumps({"conceptes": [], "cerca": "", "destacat": None, "state": "0"}).encode("utf-8")
        items_by_id: dict[str, dict[str, Any]] = {}
        raw_pages: list[dict[str, Any]] = []
        total_pages: int | None = None
        # e-TAULER's API is zero-indexed even though the UI's labels are not.
        page = 0
        truncated = False
        while page <= max_pages:
            url = f"{BASE}/api/edictes?page={page}&{query}"
            try:
                response = fetch_json(url, data=body, user_agent=self.user_agent)
            except Exception:
                truncated = True
                break
            if not isinstance(response, dict) or not isinstance(response.get("edictes"), list):
                truncated = True
                break
            raw_pages.append(response)
            page_items = response["edictes"]
            for item in page_items:
                key = str(item.get("id_edicte") or "")
                if key:
                    items_by_id.setdefault(key, item)
            try:
                total_pages = int(response.get("totalPages"))
                expected_total = int(response.get("totalEdictes"))
                current = int(response.get("currentPage", page))
            except (TypeError, ValueError):
                truncated = True
                break
            if current != page or total_pages <= page or len(items_by_id) > expected_total:
                truncated = True
                break
            if page == total_pages - 1:
                if len(items_by_id) != expected_total:
                    truncated = True
                break
            if not page_items:
                truncated = True
                break
            page += 1
        else:
            truncated = True
        if total_pages is not None and len(raw_pages) < total_pages:
            truncated = True

        details: dict[str, dict[str, Any]] = {}
        detail_failures: list[str] = []

        def get_detail(key: str) -> tuple[str, Any]:
            url = f"{BASE}/api/edictes/{urllib.parse.quote(key)}?{query}"
            return key, fetch_json(url, user_agent=self.user_agent)

        # A small fixed pool keeps the public official service responsive while
        # avoiding hundreds of slow sequential calls for its public archive.
        if not truncated or items_by_id:
            with ThreadPoolExecutor(max_workers=6) as pool:
                futures = {pool.submit(get_detail, key): key for key in items_by_id}
                for future in as_completed(futures):
                    key = futures[future]
                    try:
                        detail_key, detail = future.result()
                        if isinstance(detail, dict) and str(detail.get("id_edicte")) == detail_key:
                            details[detail_key] = detail
                        else:
                            detail_failures.append(key)
                    except Exception:
                        detail_failures.append(key)
        if detail_failures:
            truncated = True
        rows = [
            _notice(item, details.get(key), entity)
            for key, item in items_by_id.items()
        ]
        if ev_dir:
            (ev_dir / "etauler_pages.json").write_text(json.dumps(raw_pages, ensure_ascii=False, indent=2), encoding="utf-8")
            (ev_dir / "etauler_details.jsonl").write_text(
                "".join(json.dumps(details[key], ensure_ascii=False) + "\n" for key in sorted(details)),
                encoding="utf-8",
            )
            (ev_dir / "etauler_capture_meta.json").write_text(json.dumps({
                "board_url": board_url,
                "api": f"{BASE}/api/edictes",
                "entity_id": entity,
                "pages_visited": len(raw_pages),
                "total_pages_reported": total_pages,
                "list_notices": len(items_by_id),
                "details_read": len(details),
                "detail_failures": sorted(detail_failures),
                "truncated": truncated,
            }, ensure_ascii=False, indent=2), encoding="utf-8")
        return BoardResult(board_url=board_url, anuncios=rows, clicks=max(0, len(raw_pages) - 1), truncated=truncated)

    # This municipality does not publish planning records through a verified
    # structured feed; the manifest disables projects and licences.
    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public planning feed"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
