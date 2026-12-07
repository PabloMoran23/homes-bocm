"""Public AOC e-TAULER and Catalan planning registry readers for Vallbona."""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

INE = "08292"
ENS = "829220002"
BOARD = f"https://tauler.seu-e.cat/inici?idEns={ENS}"
API = "https://tauler.seu-e.cat/api"
RPUC_SEARCH = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica"
RPUC_MUNICIPAL = "https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?municipiSel=08292&reqCode=cerca"
USER_AGENT = "homes-municipio-vallbona-d-anoia/1.0"
PAGE_SIZE = 100
MAX_PAGES = 100


def _request(url: str, *, data: bytes | None = None, timeout: float = 45) -> bytes:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json, application/xml, text/xml, */*"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        body = response.read(10_000_001)
    if len(body) > 10_000_000:
        raise ValueError(f"respuesta demasiado grande: {url}")
    return body


def _json(url: str, *, data: bytes | None = None, fetch: Callable[[str, bytes | None], bytes] = _request) -> dict[str, Any]:
    value = json.loads(fetch(url, data=data).decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"respuesta JSON inesperada: {url}")
    return value


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    try:
        return date.fromisoformat(raw[:10]).isoformat()
    except ValueError:
        return None


def _notice_url(ens: str, notice_id: str) -> str:
    return f"https://tauler.seu-e.cat/detall?idEns={ens}&idEdicte={urllib.parse.quote(notice_id)}"


def parse_notice(item: dict[str, Any], ens: str = ENS, detail: dict[str, Any] | None = None,
                 evidence: bytes | str | None = None) -> dict[str, Any]:
    """Normalize one unfiltered list result, adding available detailed metadata."""
    detail = detail or {}
    notice_id = str(item.get("id_edicte") or detail.get("id_edicte") or "").strip()
    if not notice_id:
        raise ValueError("edicte sense id_edicte")
    classifications = detail.get("classificacions") or item.get("classificacions") or []
    categories = [
        {k: v for k, v in {"concepte": c.get("concepte"), "categoria": c.get("categoria"),
                           "subcategoria": c.get("subcategoria")}.items() if v not in (None, "")}
        for c in classifications if isinstance(c, dict)
    ]
    attachments: list[dict[str, str]] = []
    for document in detail.get("documents") or []:
        if not isinstance(document, dict):
            continue
        uuid = document.get("uuidEdicte") or document.get("uuidDiligencia")
        if uuid:
            attachments.append({
                "id": str(uuid), "url": f"{API}/documents/{urllib.parse.quote(str(uuid))}/info?ens={ens}"
            })
    for attachment in detail.get("adjunts") or []:
        if isinstance(attachment, dict):
            url = attachment.get("url") or attachment.get("urlDocument")
            name = attachment.get("nom") or attachment.get("nomDocument") or attachment.get("titol")
            if url:
                attachments.append({"url": str(url), **({"nombre": str(name)} if name else {})})
    expediente = filename = None
    if evidence:
        try:
            root = ET.fromstring(evidence)
            for param in root.iter():
                name = (param.attrib.get("nom") or "").upper()
                value = (param.text or "").strip()
                if name == "EXPEDIENT": expediente = value or None
                elif name == "FITXER": filename = value or None
        except ET.ParseError:
            pass
    dates_source = detail or item
    result: dict[str, Any] = {
        "id": f"etauler-{ens}-{notice_id}", "fuente": "aoc_etauler", "ens": ens,
        "documento_id": notice_id, "url": _notice_url(ens, notice_id),
        "titulo": detail.get("titol") or item.get("titol") or "",
        "descripcion": detail.get("descripcio") or item.get("descripcio") or "",
        "fecha_publicacion": _iso(dates_source.get("data_publicacio")),
        "fecha_fin": _iso(dates_source.get("data_retirada")),
        "categoria": categories,
        "procedimiento": "; ".join(str(c.get("subcategoria") or c.get("categoria")) for c in categories
                                    if c.get("concepte") == "Matèries"),
        "estado_original": ", ".join(detail.get("tags") or item.get("tags") or []),
        "expediente": expediente, "archivo": filename, "adjuntos": attachments,
        "url_evidencia": f"{API}/edictes/{urllib.parse.quote(notice_id)}/evidencia?ens={ens}",
    }
    return result


def read_board(board_url: str = BOARD, *, fetch: Callable[[str, bytes | None], bytes] = _request,
               page_size: int = PAGE_SIZE, max_pages: int = MAX_PAGES) -> BoardResult:
    """Read every page (active and historic) and public document metadata."""
    query = urllib.parse.parse_qs(urllib.parse.urlparse(board_url).query)
    ens = str((query.get("idEns") or query.get("idens") or [ENS])[0])
    if ens != ENS:
        raise ValueError(f"el tablón no corresponde a Vallbona d'Anoia: ens={ens}")
    by_id: dict[str, dict[str, Any]] = {}
    truncated = False
    pages_visited = 0
    expected_pages: int | None = None
    seen_page_keys: set[tuple[int, tuple[str, ...]]] = set()
    for page in range(max_pages):
        params = urllib.parse.urlencode({"page": page, "size": page_size,
                                         "sort": "dataPublicacioEfectiva,desc", "ens": ens, "locale": "ca"})
        result = _json(f"{API}/edictes?{params}", fetch=fetch)
        rows = result.get("edictes")
        if not isinstance(rows, list) or not isinstance(result.get("totalEdictes"), int):
            raise ValueError("e-TAULER no ha retornat el llistat públic esperat")
        pages_visited += 1
        if expected_pages is None:
            expected_pages = int(result.get("totalPages") or 0)
            # The API reports zero pages for a confirmed empty listing.
            if result["totalEdictes"] == 0:
                if rows:
                    raise ValueError("llistat buit inconsistent")
                return BoardResult(board_url=board_url, anuncios=[], clicks=0, truncated=False)
            if expected_pages <= 0:
                expected_pages = (result["totalEdictes"] + page_size - 1) // page_size
        page_ids = tuple(str(row.get("id_edicte", "")) for row in rows if isinstance(row, dict))
        key = (page, page_ids)
        if key in seen_page_keys:
            truncated = True
            break
        seen_page_keys.add(key)
        if not rows:
            truncated = True
            break
        for item in rows:
            if not isinstance(item, dict) or not item.get("id_edicte"):
                truncated = True
                continue
            by_id.setdefault(str(item["id_edicte"]), item)
        if page + 1 >= expected_pages:
            break
    else:
        truncated = True
    if expected_pages is not None and pages_visited < expected_pages:
        truncated = True
    # Enrich every captured record with attachment UUIDs, original procedure and expediente/file metadata.
    def enrich(pair: tuple[str, dict[str, Any]]) -> tuple[str, dict[str, Any], bool]:
        notice_id, item = pair
        try:
            detail = _json(f"{API}/edictes/{urllib.parse.quote(notice_id)}?ens={ens}&locale=ca", fetch=fetch)
            evidence = fetch(f"{API}/edictes/{urllib.parse.quote(notice_id)}/evidencia?ens={ens}", data=None)
            return notice_id, parse_notice(item, ens, detail, evidence), False
        except Exception:
            # A notice remains useful even if its optional detail/evidence endpoint fails.
            return notice_id, parse_notice(item, ens), True
    notices_by_id: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=12) as pool:
        for notice_id, notice, failed in pool.map(enrich, by_id.items()):
            notices_by_id[notice_id] = notice
            truncated = truncated or failed
    notices = [notices_by_id[key] for key in by_id]
    # The count check detects a server-side cap or inconsistent pagination response.
    last_total = int(result["totalEdictes"])
    if len(by_id) < last_total:
        truncated = True
    return BoardResult(board_url=board_url, anuncios=notices, clicks=max(0, pages_visited - 1), truncated=truncated)


def parse_planning(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = payload.get("llistat")
    if not isinstance(rows, list) or not isinstance(payload.get("totals"), int):
        raise ValueError("resposta RPUC sense llistat municipal")
    out = []
    for row in rows:
        if not isinstance(row, dict) or not row.get("codi"):
            continue
        code = str(row["codi"])
        out.append({
            "id": f"vallbona-rpuc-{code}", "municipio": "Vallbona d'Anoia", "codigo_ine": INE,
            "titulo": row.get("tema") or row.get("instrumentca") or "Instrument de planejament urbanístic",
            "tipo": row.get("instrumentca"), "fase": None, "estado_vigencia": row.get("vigencia"),
            "fecha": _iso(row.get("data")), "fecha_aprob": _iso(row.get("dataAprovacio")),
            "fecha_publicacion": _iso(row.get("dataPublicacio")), "expediente": row.get("nomComplet"),
            "url": RPUC_MUNICIPAL,
            "url_documento": f"https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/{code}",
            "source": "RPUC - Generalitat de Catalunya", "origen": "planejament_municipal",
            "descripcion": row.get("tema") or "", "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
        })
    return out


class VallbonaDAnoiaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.vallbonadanoia.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    @staticmethod
    def parse_planning_payload(payload: dict[str, Any]) -> list[dict[str, Any]]:
        return parse_planning(payload)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        params = urllib.parse.urlencode({"municipi": INE, "idioma": "ca", "firstRecord": 0,
                                        "rpp": 1000, "sortDirection": "desc"})
        payload = _json(f"{RPUC_SEARCH}?{params}")
        rows = parse_planning(payload)
        if len(rows) < int(payload["totals"]):
            raise ValueError("la pàgina RPUC retornada està incompleta")
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": RPUC_SEARCH, "publication_ready": False}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público municipal de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
