"""e-TAULER notice capture and official RPUC planning inventory for Anglesola."""
from __future__ import annotations

import hashlib
import json
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

ENS = "2502730008"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=2502730008"
GESTIONA_BOARD_URL = "https://anglesola.eadministracio.cat/board/"
ETAULER_API = "https://tauler.seu-e.cat/api"
RPUC_LIST_URL = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?reqCode=cerca&municipiSel=25027"
RPUC_API = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica"
PAGE_SIZE = 25
RPUC_PAGE_SIZE = 100


def _iso(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d %H:%M:%S.%f"):
        try:
            return datetime.strptime(text[:26], fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _classification_metadata(classifications: list[dict[str, Any]]) -> dict[str, str | None]:
    values: dict[str, list[str]] = {"categoria": [], "procedencia": [], "tipo_documento": [], "procedimiento": []}
    concepts = {
        "matèries": "categoria",
        "procedència": "procedencia",
        "tipus de documents": "tipo_documento",
        "procediment": "procedimiento",
    }
    for row in classifications:
        field = concepts.get(str(row.get("concepte") or "").casefold())
        if field:
            value = ": ".join(str(v) for v in (row.get("categoria"), row.get("subcategoria")) if v)
            if value:
                values[field].append(value)
    return {key: "; ".join(items) or None for key, items in values.items()}


def parse_notice_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    """Normalize one unfiltered e-TAULER API page."""
    rows = payload.get("edictes")
    if not isinstance(rows, list) or not isinstance(payload.get("totalEdictes"), int):
        raise ValueError("Invalid e-TAULER notice response")
    parsed = []
    for item in rows:
        notice_id = str(item.get("id_edicte") or "").strip()
        title = str(item.get("titol") or "").strip()
        if not notice_id or not title:
            continue
        classifications = item.get("classificacions") or []
        parsed.append({
            "id": f"etauler-{ENS}-{notice_id}",
            "documento_id": notice_id,
            "fuente": "etauler",
            "sede": "tauler.seu-e.cat",
            "url": f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={notice_id}",
            "titulo": title,
            "descripcion": item.get("descripcio") or None,
            "fecha_publicacion": _iso(item.get("data_publicacio")),
            "fecha_fin": _iso(item.get("data_retirada")),
            **_classification_metadata(classifications),
            "clasificaciones": classifications,
            "tags": item.get("tags") or [],
        })
    return parsed, payload["totalEdictes"]


def collect_all_notices(
    list_page: Callable[[int, int], dict[str, Any]],
    notice_details: Callable[[str], dict[str, Any]],
    evidence: Callable[[str], str],
    document_info: Callable[[str], dict[str, Any]],
    *,
    page_size: int = PAGE_SIZE,
) -> BoardResult:
    """Read active and historic records, preserving recovered data on page gaps."""
    records: dict[str, dict[str, Any]] = {}
    truncated = False
    page = 0
    total: int | None = None
    visited: set[int] = set()
    while True:
        if page in visited:
            truncated = True
            break
        visited.add(page)
        try:
            parsed, page_total = parse_notice_page(list_page(page, page_size))
        except Exception:
            truncated = True
            break
        if total is None:
            total = page_total
        elif page_total != total:
            total = max(total, page_total)
            truncated = True
        for row in parsed:
            records.setdefault(row["id"], row)
        if len(records) >= total:
            break
        if not parsed:
            truncated = True
            break
        page += 1

    def enrich(row: dict[str, Any]) -> bool:
        notice_id = row["documento_id"]
        incomplete = False
        try:
            detail = notice_details(notice_id)
            row["clasificaciones"] = detail.get("classificacions") or row["clasificaciones"]
            row["referencias"] = detail.get("referencies") or []
            attachments = []
            for entry in detail.get("documents") or []:
                document_uuid = entry.get("uuidEdicte")
                if not document_uuid:
                    continue
                info_url = f"{ETAULER_API}/documents/{document_uuid}/info?ens={ENS}"
                attachment = {"url": info_url, "documento_id": document_uuid}
                try:
                    info = document_info(document_uuid)
                    if info.get("url"):
                        attachment["url_descarga"] = info["url"]
                except Exception:
                    incomplete = True
                attachments.append(attachment)
            for entry in detail.get("adjunts") or []:
                document_uuid = entry.get("uuidDocument") or entry.get("uuid")
                if document_uuid:
                    attachments.append({
                        "url": f"{ETAULER_API}/documents/{document_uuid}/info?ens={ENS}",
                        "documento_id": document_uuid,
                    })
            row["adjuntos"] = attachments
            xml = evidence(notice_id)
            root = ET.fromstring(xml)
            params = {el.attrib.get("nom"): el.text for el in root.iter() if el.tag.endswith("Parametre")}
            row["expediente"] = params.get("EXPEDIENT") or None
            filename = params.get("FITXER")
            if filename:
                row["archivo"] = filename
            row.update(_classification_metadata(row["clasificaciones"]))
        except Exception:
            incomplete = True
        return incomplete

    # Each notice has independent detail/evidence/document endpoints. A modest
    # worker pool keeps a full public archive capture practical without stress.
    with ThreadPoolExecutor(max_workers=8) as pool:
        truncated = truncated or any(pool.map(enrich, records.values()))

    return BoardResult(
        board_url=BOARD_URL,
        anuncios=list(records.values()),
        clicks=max(0, len(visited) - 1),
        truncated=truncated,
    )


def parse_planning_page(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    rows = payload.get("llistat")
    total = payload.get("totals")
    if not isinstance(rows, list) or not isinstance(total, int):
        raise ValueError("Invalid RPUC response")
    output = []
    for item in rows:
        code = str(item.get("codi") or "").strip()
        topic = str(item.get("tema") or item.get("instrumentca") or "").strip()
        if not code or not topic:
            continue
        output.append({
            "id": "anglesola-rpuc-" + hashlib.sha256(code.encode()).hexdigest()[:20],
            "municipio": item.get("municipi") or "Anglesola",
            "codigo_ine": "25027",
            "municipio_consulta": "Anglesola",
            "titulo": topic,
            "tipo": item.get("instrumentca") or "planejament urbanístic",
            "fecha": _iso(item.get("data")),
            "fecha_publicacion": _iso(item.get("dataPublicacio")),
            "url": RPUC_LIST_URL,
            "codi_rpuc": code,
            "expediente": item.get("nomComplet"),
            "vigencia": item.get("vigencia"),
            "source": "RPUC",
            "origen": "inventari_planejament_urbanistic",
        })
    return output, total


def merge_board_results(*results: BoardResult) -> BoardResult:
    unique: dict[str, dict[str, Any]] = {}
    clicks = 0
    truncated = False
    for result in results:
        clicks += result.clicks
        truncated = truncated or result.truncated
        for notice in result.anuncios:
            unique.setdefault(notice["id"], notice)
    return BoardResult(BOARD_URL, list(unique.values()), clicks, truncated)


class AnglesolaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.anglesola.cat")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "homes-municipio-anglesola/1.0"})

    def read_anuncios(self, board_url: str) -> BoardResult:
        def list_page(page: int, size: int) -> dict[str, Any]:
            response = self.session.post(
                f"{ETAULER_API}/edictes",
                params={"ens": ENS, "locale": "ca", "page": page, "size": size, "sort": "dataPublicacioEfectiva,desc"},
                json={"cerca": "", "state": "0", "destacat": None, "conceptes": []},
                timeout=30,
            )
            response.raise_for_status()
            return response.json()

        def get_json(path: str) -> dict[str, Any]:
            response = self.session.get(path, timeout=30)
            response.raise_for_status()
            return response.json()

        def details(notice_id: str) -> dict[str, Any]:
            return get_json(f"{ETAULER_API}/edictes/{notice_id}?ens={ENS}&locale=ca")

        def evidence(notice_id: str) -> str:
            response = self.session.get(f"{ETAULER_API}/edictes/{notice_id}/evidencia?ens={ENS}", timeout=30)
            response.raise_for_status()
            return response.text

        etauler = collect_all_notices(
            list_page, details, evidence,
            lambda document_uuid: get_json(f"{ETAULER_API}/documents/{document_uuid}/info?ens={ENS}"),
        )
        try:
            # Use the shared reader for the municipality's second public
            # Wicket/Gestiona notice board and its pagination/empty checks.
            gestiona = read_board(GESTIONA_BOARD_URL)
        except Exception:
            gestiona = BoardResult(GESTIONA_BOARD_URL, [], 0, True)
        return merge_board_results(etauler, gestiona)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        rows: dict[str, dict[str, Any]] = {}
        total: int | None = None
        first = 0
        truncated = False
        while total is None or first < total:
            response = self.session.get(RPUC_API, params={
                "municipi": "25027", "idioma": "ca", "first": first,
                "rpp": RPUC_PAGE_SIZE, "sortColumn": "", "sortDirection": "desc",
            }, timeout=30)
            response.raise_for_status()
            parsed, reported_total = parse_planning_page(response.json())
            total = reported_total if total is None else max(total, reported_total)
            for row in parsed:
                rows.setdefault(row["id"], row)
            if not parsed:
                truncated = True
                break
            first += RPUC_PAGE_SIZE
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows.values()), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "truncated": truncated or (total is not None and len(rows) < total)}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).write_text(json.dumps({"source": "RPUC", "rows": result["count"]}, ensure_ascii=False), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
