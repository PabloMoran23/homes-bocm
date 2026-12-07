"""Public AOC e-Tauler and RPUC reader for Castellet i la Gornal."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD = "https://tauler.seu-e.cat/inici?idEns=805810007"
API = "https://tauler.seu-e.cat/api"
DETAILS = "https://tauler.seu-e.cat"
BOARD_PAGE = "https://www.castelletilagornal.cat/ajuntament/anuncis-edictes"
TRANSPARENCY_MIRROR = (
    "https://seu-e.cat/ca/web/castelletilagornal/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"
)
PLANNING_PAGE = "https://www.castelletilagornal.cat/ajuntament/normativa/urbanisme"


def _request_json(url: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(url, data=data, headers={
        "User-Agent": "homes-municipio-castellet-i-la-gornal/1.0",
        "Accept": "application/json", "Content-Type": "application/json",
    }, method="GET" if data is None else "POST")
    with urlopen(request, timeout=40) as response:
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("e-Tauler response exceeds 2 MB")
        return json.loads(raw.decode("utf-8"))


def _detail_url(edicte_id: str) -> str:
    return f"{DETAILS}/detall?{urlencode({'idEns': '805810007', 'idEdicte': edicte_id})}"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return date.strptime(raw, fmt).isoformat()
        except (ValueError, AttributeError):
            pass
    # datetime.date has no strptime on older Python versions.
    from datetime import datetime
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


def _record(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    detail_available = detail is not None
    detail = detail or {}
    edicte_id = str(item.get("id_edicte") or detail.get("id_edicte") or "")
    if not edicte_id:
        raise ValueError("e-Tauler notice has no id_edicte")
    classifications = detail.get("classificacions") or item.get("classificacions") or []
    category = next((c for c in classifications if c.get("concepte") == "Matèries"), None)
    procedure = next((c for c in classifications if c.get("concepte") == "Tipus de Document"), None)
    text = " ".join(str(v) for v in (item.get("titol"), item.get("descripcio")) if v)
    expediente_match = re.search(
        r"\bexp(?:edient)?\.?\s*(?:núm\.?|nº|número)?\s*[:#]?\s*([A-Z0-9][A-Z0-9./_-]*)",
        text, re.I,
    )
    docs = []
    for doc in detail.get("documents", []):
        uuid = doc.get("uuidEdicte")
        if uuid:
            docs.append({"url": f"{API}/documents/{uuid}/info?ens=805810007", "uuid": uuid})
    attachments = [
        {"url": a.get("url"), "title": a.get("descripcio"), "uuid": a.get("uuid")}
        for a in detail.get("adjunts", []) if a.get("url")
    ]
    references = [
        {"url": r.get("url"), "title": r.get("descripcio")}
        for r in detail.get("referencies", []) if r.get("url")
    ]
    return {
        "id": "etauler-castellet-i-la-gornal-" + edicte_id,
        "fuente": "aoc_etauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": edicte_id,
        "url": _detail_url(edicte_id),
        "url_tablero": BOARD,
        "titulo": item.get("titol") or detail.get("titol") or "",
        "descripcion": item.get("descripcio") or detail.get("descripcio") or None,
        "fecha_publicacion": _iso(detail.get("data_publicacio") or item.get("data_publicacio")),
        "fecha_fin": _iso(detail.get("data_retirada") or item.get("data_retirada")),
        "categoria": category.get("categoria") if category else None,
        "subcategoria": category.get("subcategoria") if category else None,
        "procedimiento": procedure.get("subcategoria") or procedure.get("categoria") if procedure else None,
        "clasificaciones_originales": classifications,
        "estado_original": item.get("tags") or detail.get("tags") or [],
        "detalle_disponible": detail_available,
        "adjuntos": attachments + docs,
        "referencias": references,
        "expediente": expediente_match.group(1).rstrip(".,;") if expediente_match else None,
    }


def read_board(
    board_url: str = BOARD,
    *,
    fetch_json: Callable[[str, dict[str, Any] | None], dict[str, Any]] = _request_json,
    page_size: int = 25,
    max_pages: int = 1000,
) -> BoardResult:
    """Fetch every active and historic notice, including page detail metadata."""
    ens = "805810007"
    base = f"{API}/edictes"
    filters = {"conceptes": [], "cerca": "", "destacat": None, "state": "0"}
    rows: dict[str, dict[str, Any]] = {}
    items_by_id: dict[str, dict[str, Any]] = {}
    page = 0
    total_pages: int | None = None
    pages_visited = 0
    listed_count = 0
    malformed_rows = False
    while page < max_pages:
        query = urlencode({"page": page, "size": page_size,
                           "sort": "dataPublicacioEfectiva,desc", "ens": ens, "locale": "ca"})
        response = fetch_json(f"{base}?{query}", filters)
        items = response.get("edictes")
        if not isinstance(items, list):
            raise ValueError(f"Invalid e-Tauler page {page}: no edictes list")
        total_pages = int(response.get("totalPages", 0))
        pages_visited += 1
        if not items and page < total_pages:
            break
        for item in items:
            listed_count += 1
            edicte_id = str(item.get("id_edicte") or "")
            if not edicte_id:
                malformed_rows = True
                continue
            items_by_id.setdefault(edicte_id, item)
        if page + 1 >= total_pages:
            break
        if not items:
            break
        page += 1
    else:
        pages_visited = 0  # Max page cap reached before the archive ended.
    def get_detail(edicte_id: str) -> tuple[str, dict[str, Any] | None]:
        detail_query = urlencode({"ens": ens, "locale": "ca"})
        for _attempt in range(3):
            try:
                return edicte_id, fetch_json(f"{base}/{edicte_id}?{detail_query}", None)
            except Exception:
                pass
        return edicte_id, None

    # The public API rate-limits bursts; a small pool plus retries avoids gaps.
    detail_failures = False
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = [pool.submit(get_detail, key) for key in items_by_id]
        for future in as_completed(futures):
            edicte_id, detail = future.result()
            if detail is None:
                detail_failures = True
            rec = _record(items_by_id[edicte_id], detail)
            rows.setdefault(rec["id"], rec)
    listing_complete = (
        total_pages is not None
        and pages_visited == total_pages
        and listed_count == len(items_by_id)
        and not malformed_rows
    )
    return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=page,
                       truncated=not listing_complete or detail_failures)


class CastelletILaGornalAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.castelletilagornal.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def parse_projects(page: str) -> list[dict[str, Any]]:
        """The municipal planning page links the current POUM in the RPUC."""
        import re
        from html import unescape
        links = re.findall(r'href=["\']([^"\']*(?:rpuc|dtes\.gencat\.cat)[^"\']*)["\']', page, re.I)
        links = list(dict.fromkeys(unescape(link) for link in links if "rpuc" in link.lower()))
        if not links:
            raise ValueError("Municipal Urbanisme page no longer exposes its RPUC plan")
        url = links[0]
        return [{
            "id": "castellet-i-la-gornal-poum-" + hashlib.sha256(url.encode()).hexdigest()[:14],
            "municipio": "Castellet i la Gornal", "codigo_ine": "08058",
            "titulo": "Pla d'ordenació urbanística municipal de Castellet i la Gornal",
            "tipo": "POUM", "fase": None, "fecha": None, "fecha_publicacion": None,
            "url": PLANNING_PAGE, "url_documento": url, "source": "ayuntamiento",
            "origen": "planejament_municipal", "lat": None, "lon": None,
            "geometry": None, "publication_ready": False,
        }]

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_PAGE, headers={"User-Agent": "homes-municipio/1.0"})
        with urlopen(request, timeout=40) as response:
            page = response.read(2_000_001).decode(response.headers.get_content_charset() or "utf-8")
        rows = self.parse_projects(page)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_PAGE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
