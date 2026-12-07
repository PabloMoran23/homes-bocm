"""Public e-Tauler board and planning inventory for Sant Llorenç Savall."""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from xml.etree import ElementTree

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "822330008"
API = "https://tauler.seu-e.cat/api"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=822330008"
PLANNING_URL = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/"
PGOU_DOCUMENT_URL = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=161371&downloadType=1&idioma=ca"
MODIFICATION_DOCUMENT_URL = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/documents?documentId=675076&downloadType=1&idioma=ca"
USER_AGENT = "homes-municipio-sant-llorenc-savall/1.0"
PAGE_SIZE = 100


def _iso(value: Any) -> str | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        try:
            day, month, year = str(value).split("/")
            return date(int(year), int(month), int(day)).isoformat()
        except (ValueError, TypeError):
            return None


def _classification_fields(edict: dict[str, Any]) -> dict[str, Any]:
    classifications = edict.get("classificacions") or []
    return {
        "classificacions": classifications,
        "categoria": next((c.get("categoria") for c in classifications if c.get("concepte") == "Matèries"), None),
        "subcategoria": next((c.get("subcategoria") for c in classifications if c.get("concepte") == "Matèries"), None),
        "procedencia": next((c.get("categoria") for c in classifications if c.get("concepte") == "Procedència"), None),
        "procedencia_detall": next((c.get("subcategoria") for c in classifications if c.get("concepte") == "Procedència"), None),
        "tipus_document": next((c.get("categoria") for c in classifications if c.get("concepte") == "Tipus de documents"), None),
        "tipus_document_detall": next((c.get("subcategoria") for c in classifications if c.get("concepte") == "Tipus de documents"), None),
    }


def parse_notice(edict: dict[str, Any], detail: dict[str, Any] | None = None,
                 evidence: str | None = None) -> dict[str, Any]:
    """Normalize one unfiltered e-Tauler listing record and its optional detail."""
    notice_id = str(edict.get("id_edicte") or (detail or {}).get("id_edicte") or "")
    if not notice_id:
        raise ValueError("e-Tauler record has no id_edicte")
    detail = detail or {}
    source_url = f"https://tauler.seu-e.cat/detall?idEns={ENS_ID}&idEdicte={notice_id}"
    documents = detail.get("documents") or []
    attachments = detail.get("adjunts") or []
    links = []
    for doc in documents:
        uuid = doc.get("uuidEdicte") or doc.get("uuidDiligencia")
        if uuid:
            links.append({"tipo": "documento", "url": f"{API}/documents/{uuid}/info?ens={ENS_ID}"})
    for attach in attachments:
        uuid = attach.get("uuidDocument") or attach.get("uuid")
        if uuid:
            links.append({"tipo": "adjunto", "url": f"{API}/documents/{uuid}/info?ens={ENS_ID}"})
        elif attach.get("url"):
            links.append({"tipo": "adjunto", "url": attach["url"]})
    expediente = nombre_archivo = None
    if evidence:
        try:
            root = ElementTree.fromstring(evidence)
            params = {node.get("nom"): node.text for node in root.iter() if node.tag.endswith("Parametre")}
            expediente = params.get("EXPEDIENT")
            nombre_archivo = params.get("FITXER")
        except ElementTree.ParseError:
            pass
    item = {
        "id": f"etauler-sant-llorenc-savall-{notice_id}",
        "fuente": "etauler_aoc",
        "sede": ENS_ID,
        "documento_id": notice_id,
        "url": source_url,
        "url_fuente": BOARD_URL,
        "url_evidencia": f"{API}/edictes/{notice_id}/evidencia?ens={ENS_ID}",
        "expediente": expediente,
        "archivo": nombre_archivo,
        "titulo": edict.get("titol") or detail.get("titol") or "",
        "descripcion": edict.get("descripcio") or detail.get("descripcio"),
        "fecha_publicacion": _iso(edict.get("data_publicacio") or detail.get("data_publicacio")),
        "fecha_fin": _iso(edict.get("data_retirada") or detail.get("data_retirada")),
        "estado_original": edict.get("tags") or detail.get("tags") or [],
        "enlaces_adjuntos": links,
        "referencias": detail.get("referencies") or [],
        "esmena": detail.get("esmena"),
        **_classification_fields(edict if edict.get("classificacions") else detail),
    }
    return item


def read_board_pages(
    board_url: str,
    *,
    get_json: Callable[[str], dict[str, Any]],
    get_evidence: Callable[[str], str] | None = None,
    page_size: int = PAGE_SIZE,
    delay_s: float = 0.05,
) -> BoardResult:
    """Read every page and record detail from the public e-Tauler API."""
    records: dict[str, dict[str, Any]] = {}
    total_pages: int | None = None
    reported_total: int | None = None
    truncated = False
    calls = 0
    for page in range(10000):
        query = urlencode({"ens": ENS_ID, "locale": "ca", "page": page, "size": page_size,
                           "sort": "dataPublicacioEfectiva,desc"})
        try:
            payload = get_json(f"{API}/edictes?{query}")
            calls += 1
        except Exception:
            truncated = True
            break
        if not isinstance(payload, dict) or not isinstance(payload.get("edictes"), list):
            truncated = True
            break
        if total_pages is None:
            total_pages = int(payload.get("totalPages") or 0)
            reported_total = int(payload.get("totalEdictes") or 0)
            if total_pages < 1 and reported_total:
                total_pages = (reported_total + page_size - 1) // page_size
        for edict in payload["edictes"]:
            notice_id = str(edict.get("id_edicte") or "")
            if not notice_id:
                truncated = True
                continue
            records.setdefault(notice_id, edict)
        if page + 1 >= (total_pages or 1):
            break
        if not payload["edictes"]:
            truncated = True
            break
        if delay_s:
            time.sleep(delay_s)
    else:
        truncated = True

    if total_pages is None:
        return BoardResult(board_url=board_url, anuncios=[], clicks=calls, truncated=True)
    if reported_total is not None and len(records) != reported_total:
        truncated = True

    def detail_record(pair: tuple[str, dict[str, Any]]) -> tuple[dict[str, Any], bool]:
        notice_id, edict = pair
        try:
            detail = get_json(f"{API}/edictes/{notice_id}?ens={ENS_ID}&locale=ca")
            evidence = get_evidence(f"{API}/edictes/{notice_id}/evidencia?ens={ENS_ID}") if get_evidence else None
            return parse_notice(edict, detail, evidence), False
        except Exception:
            # Keep the listing record if detail fails; metadata gaps are explicit.
            try:
                return parse_notice(edict), True
            except ValueError:
                return {}, True

    with ThreadPoolExecutor(max_workers=12) as executor:
        detailed = list(executor.map(detail_record, records.items()))
    results = [row for row, _failed in detailed if row]
    truncated = truncated or any(failed for _row, failed in detailed)
    calls += len(records) * (2 if get_evidence else 1)
    return BoardResult(board_url=board_url, anuncios=results, clicks=calls, truncated=truncated)


class SantLlorencSavallAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT), "Accept": "application/json"})

        def get_json(url: str) -> dict[str, Any]:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            return response.json()

        def get_text(url: str) -> str:
            response = session.get(url, timeout=30)
            response.raise_for_status()
            return response.text

        return read_board_pages(board_url, get_json=get_json, get_evidence=get_text,
                                delay_s=float(self.config.get("request_delay_s", 0.05)))

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        # RPUC's verified municipal general-plan document is indexed publicly and
        # directly linked from the municipality's transparency portal.
        rows = [
            {
                "id": "sant-llorenc-savall-rpuc-pgou-161371",
                "municipio": "Sant Llorenç Savall",
                "codigo_ine": "08223",
                "titulo": "Pla general municipal d'ordenació de Sant Llorenç Savall",
                "tipo": "planeamiento_urbanistico",
                "fecha": None,
                "fecha_publicacion": None,
                "url": PGOU_DOCUMENT_URL,
                "url_inventario": PLANNING_URL,
                "source": "Generalitat de Catalunya - RPUC",
                "origen": "planejament_general_vigent",
                "publication_ready": False,
                "geometry_status": "No se ha verificado geometría de proyectos individuales",
            },
            {
                "id": "sant-llorenc-savall-rpuc-modificacio-675076",
                "municipio": "Sant Llorenç Savall",
                "codigo_ine": "08223",
                "titulo": "Aprovació definitiva de la modificació puntual del Pla general (RPUC: AD MPPG)",
                "tipo": "planeamiento_urbanistico",
                "fecha": None,
                "fecha_publicacion": None,
                "url": MODIFICATION_DOCUMENT_URL,
                "url_inventario": PLANNING_URL,
                "source": "Generalitat de Catalunya - RPUC",
                "origen": "modificacio_planejament",
                "publication_ready": False,
                "geometry_status": "No se ha verificado geometría de proyectos individuales",
            },
        ]
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False,
                "coverage": "PGO vigente y modificación definitiva localizada; inventario histórico completo no extraído"}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)
