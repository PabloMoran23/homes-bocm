"""Public AOC e-TAULER reader for Ajuntament de Mediona."""
from __future__ import annotations

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "812280001"
BOARD_URL = f"https://tauler.seu-e.cat/inici?idEns={ENS_ID}"
API = "https://tauler.seu-e.cat/api"
USER_AGENT = "homes-municipio-mediona/1.0"
PAGE_SIZE = 100
MAX_PAGES = 1000
PLANNING_URL = "https://seu-e.cat/es/web/mediona/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic"
PLANNING_DOCUMENTS_URL = "https://mediona.cat/ordenacio-urbanistica/"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    return None


class _PlanningRows(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self.row: list[str] | None = None
        self.cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self.row = []
        elif tag == "td" and self.row is not None:
            self.cell = []

    def handle_data(self, data: str) -> None:
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.row:
                self.rows.append(self.row)
            self.row = None
        elif tag in {"tbody", "table"} and self.row is not None:
            # The transparency page's published table omits its closing </tr>.
            if self.row:
                self.rows.append(self.row)
            self.row = None


def parse_projects(page: str) -> list[dict[str, Any]]:
    """Extract the published planning rows from Mediona's transparency page."""
    parser = _PlanningRows()
    parser.feed(page)
    records = []
    for row in parser.rows:
        if len(row) < 10 or not row[0] or not row[1] or not row[4]:
            continue
        approval, publication, _rank, instrument, expediente, authority, topic, diary, _link, _docs, *extra = row
        if not ("POUM" in topic.upper() or "urbanístic" in instrument.lower()):
            continue
        identity = f"08122|{expediente}|{publication}"
        records.append({
            "id": "mediona-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
            "municipio": "Mediona", "codigo_ine": "08122",
            "titulo": f"{topic} de Mediona ({instrument})",
            "tipo": instrument, "fase": "aprobación definitiva",
            "fecha": None, "fecha_aprob": _iso(approval), "fecha_publicacion": _iso(publication),
            "url": PLANNING_URL, "url_documento": PLANNING_DOCUMENTS_URL,
            "source": "ayuntamiento", "origen": "planejament_municipal",
            "expediente": expediente, "organismo": authority,
            "publicacion_diario_oficial": diary,
            "descripcion": "Planejament urbanístic municipal publicat al portal de transparència.",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registre oficial no publica geometria del planejament.",
        })
    if not records:
        raise ValueError("No se encontró el registro POUM esperado en la fuente oficial")
    return records


def _json(request: Request) -> dict[str, Any]:
    with urlopen(request, timeout=40) as response:
        payload = response.read(4_000_001)
    if len(payload) > 4_000_000:
        raise ValueError("e-TAULER response exceeded 4 MB")
    data = json.loads(payload.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Unexpected e-TAULER response")
    return data


def _request(url: str, *, payload: dict[str, Any] | None = None) -> Request:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return Request(url, data=body, headers=headers)


def parse_notice(listing: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize one official API item without inferring undocumented dates."""
    detail = detail or {}
    item = {**listing, **detail}
    edict_id = str(item.get("id_edicte") or "").strip()
    if not edict_id:
        raise ValueError("e-TAULER notice has no id_edicte")
    classes = item.get("classificacions") or []
    cats = [
        {k: c.get(k) for k in ("concepte", "categoria", "subcategoria", "tipus") if c.get(k) is not None}
        for c in classes if isinstance(c, dict)
    ]
    attachments = []
    for doc in item.get("documents") or []:
        uuid = doc.get("uuidEdicte") or doc.get("uuidDiligencia")
        if uuid:
            attachments.append({"url": f"{API}/documents/{uuid}/info?ens={ENS_ID}", "document_id": uuid})
    for attachment in item.get("adjunts") or []:
        attachments.append({"url": attachment.get("url"), "titulo": attachment.get("descripcio")})
    detail_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={edict_id}"
    procedure = [c.get("subcategoria") for c in cats if c.get("concepte") == "Procedència" and c.get("subcategoria")]
    return {
        "id": "mediona-etauler-" + hashlib.sha256(f"{ENS_ID}|{edict_id}".encode()).hexdigest()[:24],
        "fuente": "aoc_etauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": edict_id,
        "url": detail_url,
        "url_tablero": BOARD_URL,
        "titulo": item.get("titol") or "",
        "descripcion": item.get("descripcio") or item.get("descipcio_esmena") or "",
        "fecha_publicacion": _iso(item.get("data_publicacio")),
        "fecha_fin": _iso(item.get("data_retirada")),
        "categoria": "; ".join(dict.fromkeys(str(c["categoria"]) for c in cats if c.get("categoria"))) or None,
        "categorias_originales": cats,
        "procedimiento": "; ".join(dict.fromkeys(str(p) for p in procedure)) or None,
        "tags_originales": item.get("tags") or [],
        "referencias": item.get("referencies") or [],
        "documentos": attachments,
        "raw": {"ens_id": ENS_ID, "id_edicte": edict_id, "classificacions": cats, "tags": item.get("tags") or []},
    }


def _read_anuncios(board_url: str, get_json: Callable[[Request], dict[str, Any]]) -> BoardResult:
    if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
        raise ValueError(f"Unexpected Mediona e-TAULER board URL: {board_url}")
    listings: dict[str, dict[str, Any]] = {}
    pages_visited = 0
    truncated = False
    # AOC state 1 is active and state 2 is the public historical archive.
    # State 0 means unpublished and is intentionally outside public captures.
    for state in ("1", "2"):
        filters = {"conceptes": [], "cerca": "", "destacat": None, "state": state}
        page = 0
        expected_pages: int | None = None
        while page < MAX_PAGES:
            query = urlencode({"page": page, "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "ca"})
            url = f"{API}/edictes?{query}"
            try:
                result = get_json(_request(url, payload=filters))
            except Exception:
                truncated = True
                break
            pages_visited += 1
            items = result.get("edictes")
            if not isinstance(items, list):
                truncated = True
                break
            try:
                total_items = int(result.get("totalEdictes"))
                expected_pages = int(result.get("totalPages"))
            except (TypeError, ValueError):
                truncated = True
                break
            if total_items > 0 and not items:
                truncated = True
                break
            if expected_pages and page >= expected_pages:
                break
            for listing in items:
                if not isinstance(listing, dict) or not listing.get("id_edicte"):
                    truncated = True
                    continue
                notice_id = str(listing["id_edicte"])
                listings.setdefault(notice_id, listing)
            page += 1
            if not items or (expected_pages is not None and page >= expected_pages):
                break
        else:
            truncated = True
    notices: dict[str, dict[str, Any]] = {}
    def fetch_detail(notice_id: str) -> tuple[str, dict[str, Any] | None]:
        url = f"{API}/edictes/{notice_id}?ens={ENS_ID}&locale=ca"
        try:
            return notice_id, get_json(_request(url))
        except Exception:
            return notice_id, None

    # Detail lookups are independent; bounded concurrency keeps full archive
    # refreshes practical while remaining gentle to the public service.
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(fetch_detail, notice_id) for notice_id in listings]
        for future in as_completed(futures):
            notice_id, detail = future.result()
            if detail is None:
                truncated = True
            try:
                notices[notice_id] = parse_notice(listings[notice_id], detail)
            except (TypeError, ValueError):
                truncated = True
    ordered = [notices[key] for key in listings if key in notices]
    return BoardResult(board_url=board_url, anuncios=ordered, clicks=pages_visited, truncated=truncated)


class MedionaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://seu-e.cat/ca/web/mediona")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return _read_anuncios(board_url, _json)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_URL, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=40) as response:
            page = response.read(2_000_001)
        if len(page) > 2_000_000:
            raise ValueError("Planning source exceeded 2 MB")
        projects = parse_projects(page.decode("utf-8", "replace"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in projects), encoding="utf-8")
        return {"status": "ok", "rows": len(projects), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público fiable de licencias."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
