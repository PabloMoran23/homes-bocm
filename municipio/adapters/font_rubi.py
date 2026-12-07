"""Public Font-rubí municipal e-Tauler and planning-register reader."""
from __future__ import annotations

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.error import URLError
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "808500000"
TAULER = "https://tauler.seu-e.cat"
BOARD_URL = f"{TAULER}/inici?idEns={ENS_ID}"
MUNICIPAL_BOARD_PAGE = "https://www.font-rubi.org/ajuntament/transparencia/tauler-danuncis"
TRANSPARENCY_BOARD_PAGE = (
    "https://seu-e.cat/ca/web/font-rubi/govern-obert-i-transparencia/"
    "accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis"
)
PLANNING_PAGE = "https://www.font-rubi.cat/tramits/urbanisme"
PLANNING_REGISTER = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/llistatResultats"
PAGE_SIZE = 10
MAX_PAGES = 10000


def _request_json(url: str, *, timeout: float = 35) -> dict[str, Any]:
    req = Request(url, headers={
        "Accept": "application/json",
        "User-Agent": "homes-municipio-font-rubi/1.0 (public read-only capture)",
        "Referer": BOARD_URL,
    })
    with urlopen(req, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Resposta JSON inesperada: {url}")
    return payload


def _request_text(url: str, *, timeout: float = 35) -> str:
    req = Request(url, headers={
        "Accept": "application/xml,text/xml,*/*",
        "User-Agent": "homes-municipio-font-rubi/1.0 (public read-only capture)",
        "Referer": BOARD_URL,
    })
    with urlopen(req, timeout=timeout) as response:
        return response.read().decode("utf-8", "replace")


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            pass
    try:
        return date.fromisoformat(raw[:10]).isoformat()
    except ValueError:
        return None


def _classification_text(classifications: list[dict[str, Any]], field: str) -> str | None:
    values = []
    for item in classifications:
        value = item.get(field)
        if value and str(value) not in values:
            values.append(str(value))
    return " / ".join(values) or None


def _stable_id(item_id: Any) -> str:
    # Source namespace plus official e-Tauler edict identifier.
    token = str(item_id or "").strip()
    if not token:
        raise ValueError("Anunci e-Tauler sense id_edicte")
    return "font-rubi-etauler-" + hashlib.sha256(f"{ENS_ID}:{token}".encode()).hexdigest()[:20]


def _list_record(item: dict[str, Any]) -> dict[str, Any]:
    item_id = str(item.get("id_edicte") or "")
    classifications = item.get("classificacions") or []
    if not isinstance(classifications, list):
        classifications = []
    url = f"{TAULER}/detall?idEns={ENS_ID}&idEdicte={item_id}"
    return {
        "id": _stable_id(item_id),
        "fuente": "etauler_aoc",
        "sede": "tauler.seu-e.cat",
        "documento_id": item_id,
        "url": url,
        "titulo": item.get("titol") or "",
        "descripcion": item.get("descripcio") or "",
        "fecha_publicacion": _iso_date(item.get("data_publicacio")),
        "fecha_fin": _iso_date(item.get("data_retirada")),
        "categoria": _classification_text(classifications, "categoria"),
        "procedimiento": _classification_text(classifications, "subcategoria"),
        "expediente": None,
        "fichero_publicado": None,
        "clasificaciones_originales": classifications,
        "estado_original": item.get("tags") or [],
        "referencias": [],
        "adjuntos": [],
        "documentos": [],
    }


def _detail_links(rec: dict[str, Any], detail: dict[str, Any]) -> None:
    for key in ("referencias", "adjunts"):
        entries = detail.get(key) or []
        if not isinstance(entries, list):
            continue
        normalized = []
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            copied = {k: v for k, v in entry.items() if v is not None}
            href = copied.get("url")
            if href:
                href = urljoin(TAULER + "/", str(href))
                if urlparse(href).scheme not in ("http", "https"):
                    continue
                copied["url"] = href
            normalized.append(copied)
        rec["referencias" if key == "referencias" else "adjuntos"] = normalized
    documents = detail.get("documents") or []
    if isinstance(documents, list):
        for doc in documents:
            if not isinstance(doc, dict):
                continue
            for field in ("uuidEdicte", "uuidDiligencia"):
                uuid = doc.get(field)
                if uuid:
                    rec["documentos"].append({
                        "uuid": uuid,
                        "tipo": "edicte" if field == "uuidEdicte" else "diligencia",
                        "url": f"{TAULER}/api/documents/{uuid}/info?ens={ENS_ID}",
                    })
    # The detail payload is the authoritative source for the source category,
    # description, references, and amendments when those fields are populated.
    classifications = detail.get("classificacions") or []
    if isinstance(classifications, list) and classifications:
        rec["clasificaciones_originales"] = classifications
        rec["categoria"] = _classification_text(classifications, "categoria")
        rec["procedimiento"] = _classification_text(classifications, "subcategoria")
    if detail.get("descripcio"):
        rec["descripcion"] = detail["descripcio"]
    for field in ("esmena", "esmenat", "descipcio_esmena"):
        if detail.get(field):
            rec[field] = detail[field]


def read_board(
    board_url: str,
    *,
    fetch_json: Callable[[str], dict[str, Any]] = _request_json,
    fetch_evidence: Callable[[str], str] = _request_text,
    max_pages: int = MAX_PAGES,
    page_size: int = PAGE_SIZE,
    detail_workers: int = 8,
) -> BoardResult:
    """Read every active and historic page from AOC e-Tauler without filters."""
    # board_url is the official SPA link; API pagination is an exposed public
    # read-only endpoint and the source page does not impose category filters.
    by_id: dict[str, dict[str, Any]] = {}
    truncated = False
    expected_pages: int | None = None
    pages_seen: set[int] = set()
    page = 0
    while page < max_pages:
        if page in pages_seen:
            truncated = True
            break
        pages_seen.add(page)
        query = urlencode({"page": page, "size": page_size,
                           "sort": "dataPublicacioEfectiva,desc", "ens": ENS_ID, "locale": "ca"})
        listing = fetch_json(f"{TAULER}/api/edictes?{query}")
        items = listing.get("edictes")
        if not isinstance(items, list):
            raise ValueError(f"La pàgina {page} de e-Tauler no contiene edictes")
        if expected_pages is None:
            expected_pages = int(listing.get("totalPages") or 0)
            total = int(listing.get("totalEdictes") or 0)
            if total and expected_pages == 0:
                raise ValueError("e-Tauler indica anuncios pero no informa totalPages")
        if not items and page < (expected_pages or 0):
            truncated = True
            break
        for item in items:
            if not isinstance(item, dict):
                truncated = True
                continue
            rec = _list_record(item)
            by_id.setdefault(rec["documento_id"], rec)
        if expected_pages is None or page + 1 >= expected_pages:
            break
        page += 1
    else:
        truncated = True
    if expected_pages is not None and len(pages_seen) < expected_pages:
        truncated = True

    # Details expose attachments and amendment metadata omitted from the list.
    # Keep every list record if an individual detail endpoint is unavailable,
    # while marking the capture incomplete so a later complete run can repair it.
    records = list(by_id.values())
    def get_detail(rec: dict[str, Any]) -> tuple[str, dict[str, Any] | None, str | None]:
        url = f"{TAULER}/api/edictes/{rec['documento_id']}?ens={ENS_ID}&locale=ca"
        try:
            detail = fetch_json(url)
        except Exception:
            detail = None
        evidence = None
        if detail is not None:
            try:
                evidence = fetch_evidence(
                    f"{TAULER}/api/edictes/{rec['documento_id']}/evidencia?ens={ENS_ID}"
                )
            except Exception:
                pass
        return rec["documento_id"], detail, evidence
    with ThreadPoolExecutor(max_workers=max(1, detail_workers)) as pool:
        futures = [pool.submit(get_detail, rec) for rec in records]
        detail_by_id: dict[str, tuple[dict[str, Any] | None, str | None]] = {}
        for future in as_completed(futures):
            key, detail, evidence = future.result()
            detail_by_id[key] = (detail, evidence)
    for rec in records:
        detail, evidence = detail_by_id.get(rec["documento_id"], (None, None))
        if detail is None:
            truncated = True
        else:
            _detail_links(rec, detail)
        if evidence:
            rec["url_evidencia"] = (
                f"{TAULER}/api/edictes/{rec['documento_id']}/evidencia?ens={ENS_ID}"
            )
            try:
                root = ElementTree.fromstring(evidence)
                params = {
                    node.get("nom"): (node.get("value") or (node.text or "").strip())
                    for node in root.iter()
                    if node.tag.rsplit("}", 1)[-1] == "Parametre"
                }
                if params.get("EXPEDIENT"):
                    rec["expediente"] = params["EXPEDIENT"]
                if params.get("FITXER"):
                    rec["fichero_publicado"] = params["FITXER"]
                evidence_date = _iso_date(params.get("DATA-PUBLICACIO"))
                if evidence_date and not rec.get("fecha_publicacion"):
                    rec["fecha_publicacion"] = evidence_date
            except ElementTree.ParseError:
                truncated = True
        else:
            truncated = True
    return BoardResult(board_url=board_url, anuncios=records, clicks=len(pages_seen), truncated=truncated)


class FontRubiAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.font-rubi.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url)

    def _write_projects(self, out_jsonl: Path) -> dict[str, Any]:
        # The municipality points residents to the official RPUC, which provides
        # a reliable inventory of active urban plans but not execution geometry.
        rows = [{
            "id": "font-rubi-rpuc-" + hashlib.sha256(PLANNING_REGISTER.encode()).hexdigest()[:14],
            "municipio": "Font-rubí", "codigo_ine": "08085",
            "titulo": "Planejament urbanístic municipal de Font-rubí",
            "tipo": "Planeamiento urbanístico", "fase": None,
            "fecha": None, "fecha_publicacion": None, "fecha_aprob": None,
            "url": PLANNING_PAGE, "url_documento": PLANNING_REGISTER,
            "source": "ayuntamiento", "origen": "planejament_municipal",
            "descripcion": "Consulta del registre oficial de tots els expedients de planejament urbanístic de Font-rubí.",
            "lat": None, "lon": None, "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registre exposa instruments i documents, no geometria verificada per a aquest registre.",
        }]
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_REGISTER, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_projects(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
