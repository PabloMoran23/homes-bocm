"""Municipal e-TAULER and official RPUC sources for Vilanova de Bellpuig."""
from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

INE = "25248"
ENS = "2524830008"
BOARD_URL = "https://tauler.seu-e.cat/inici?idEns=2524830008"
API = "https://tauler.seu-e.cat/api"
URBANISM_URL = "https://www.vilanovadebellpuig.cat/informacio-oficial/informacio-urbanistica"
POUM_URL = "https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/261282"
PAGE_SIZE = 25
MAX_PAGES_PER_STATE = 1000


def parse_notice_date(value: Any) -> str | None:
    """Normalize documented API ISO or Catalan/Spanish DMY dates."""
    if not value:
        return None
    text = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if match:
        day, month, year = map(int, match.groups())
        try:
            from datetime import date
            return date(year, month, day).isoformat()
        except ValueError:
            return None
    return None


def parse_notice(row: dict[str, Any], detail: dict[str, Any] | None = None,
                 evidence: str | None = None) -> dict[str, Any]:
    """Map one unfiltered source record while preserving its original labels."""
    detail = detail or {}
    notice_id = str(row.get("id_edicte") or detail.get("id_edicte") or "")
    if not notice_id:
        raise ValueError("e-TAULER notice has no id_edicte")
    classifications = detail.get("classificacions") or row.get("classificacions") or []
    files: list[dict[str, Any]] = []
    expediente = None
    if evidence:
        try:
            root = ET.fromstring(evidence)
            for param in root.iter():
                if param.tag.rsplit("}", 1)[-1] != "Parametre":
                    continue
                name = (param.attrib.get("nom") or "").upper()
                value = (param.text or "").strip()
                if name == "EXPEDIENT" and value:
                    expediente = value
                elif name == "FITXER" and value:
                    files.append({"nombre": value})
        except ET.ParseError:
            pass
    docs = detail.get("documents") or []
    for doc in docs:
        uuid = doc.get("uuidDocument") or doc.get("uuidEdicte")
        if uuid:
            info_url = f"{API}/documents/{uuid}/info?ens={ENS}"
            files.append({"url": info_url, "documento_id": str(uuid)})
    for attachment in detail.get("adjunts") or []:
        if isinstance(attachment, dict):
            files.append({k: v for k, v in attachment.items() if v is not None})

    result: dict[str, Any] = {
        "id": f"etauler-vilanova-de-bellpuig-{notice_id}",
        "fuente": "etauler_aoc",
        "municipio": "Vilanova de Bellpuig",
        "codigo_ine": INE,
        "documento_id": notice_id,
        "titulo": row.get("titol") or detail.get("titol") or "",
        "descripcion": detail.get("descripcio") or row.get("descripcio") or "",
        "url": f"https://tauler.seu-e.cat/detall?idEns={ENS}&idEdicte={notice_id}",
        "url_fuente": BOARD_URL,
        "fecha_publicacion": parse_notice_date(row.get("data_publicacio")),
        "fecha_fin": parse_notice_date(row.get("data_retirada")),
        "categoria": classifications,
        # e-TAULER exposes an expediente field in signed evidence, but no
        # separate procedure field; do not relabel the expediente as one.
        "procedimiento": None,
        "expediente": expediente,
        "documentos": files,
        "estado_original": row.get("tags") or detail.get("tags") or [],
        "referencias": detail.get("referencies") or [],
        "esmena": detail.get("esmena") or {},
        "esmenat": detail.get("esmenat") or {},
    }
    # Keep one official file name even when it has no separately addressable URL.
    if files:
        result["adjuntos"] = files
    return result


def fetch_notice_pages(fetch_page: Callable[[str, int], dict[str, Any]],
                       max_pages: int = MAX_PAGES_PER_STATE) -> tuple[list[dict[str, Any]], int, bool]:
    """Read both active and archive lists, following their declared page counts."""
    records: dict[str, dict[str, Any]] = {}
    pages = 0
    truncated = False
    for state in ("1", "2"):
        page = 0
        expected_pages: int | None = None
        seen_signatures: set[tuple[str, ...]] = set()
        while page < max_pages:
            payload = fetch_page(state, page)
            pages += 1
            rows = payload.get("edictes")
            if not isinstance(rows, list):
                truncated = True
                break
            current_page = payload.get("currentPage", page)
            if current_page != page:
                truncated = True
                break
            total_pages = payload.get("totalPages")
            if not isinstance(total_pages, int) or total_pages < 0:
                truncated = True
                break
            if expected_pages is None:
                expected_pages = total_pages
            elif total_pages != expected_pages:
                truncated = True
                break
            signature = tuple(str(row.get("id_edicte") or "") for row in rows)
            if signature and signature in seen_signatures:
                truncated = True
                break
            seen_signatures.add(signature)
            for row in rows:
                if row.get("id_edicte") is not None:
                    records.setdefault(str(row["id_edicte"]), row)
            if not rows and page < total_pages - 1:
                truncated = True
                break
            page += 1
            if page >= expected_pages:
                break
        else:
            truncated = True
        if expected_pages is not None and page < expected_pages:
            truncated = True
    return list(records.values()), pages, truncated


class VilanovaDeBellpuigAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.vilanovadebellpuig.cat")

    @staticmethod
    def _headers() -> dict[str, str]:
        return {
            "User-Agent": "homes-municipio-vilanova-de-bellpuig/1.0",
            "Accept": "application/json, text/plain, */*",
            "Origin": "https://tauler.seu-e.cat",
            "Referer": BOARD_URL,
        }

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        headers = self._headers()
        response = session.get(board_url, headers=headers, timeout=30)
        response.raise_for_status()
        pages_raw: list[dict[str, Any]] = []

        def fetch_page(state: str, page: int) -> dict[str, Any]:
            params = {"page": page, "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc",
                      "ens": ENS, "locale": "ca"}
            body = {"conceptes": [], "cerca": "", "destacat": None, "state": state}
            result = session.post(f"{API}/edictes?{urlencode(params)}", headers={**headers, "Content-Type": "application/json"}, json=body, timeout=30)
            result.raise_for_status()
            payload = result.json()
            pages_raw.append({"state": state, "page": page, "payload": payload})
            evidence_dir = self.config.get("evidence_dir")
            if evidence_dir:
                target = Path(str(evidence_dir))
                target.mkdir(parents=True, exist_ok=True)
                (target / f"etauler_{state}_{page:04d}.json").write_text(
                    json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            return payload

        rows, pages, truncated = fetch_notice_pages(fetch_page)
        # The source issues a public, time-limited document URL on request.
        # Retain the stable official info endpoint alongside that URL.
        output_by_id: dict[str, dict[str, Any]] = {}
        evidence_dir = self.config.get("evidence_dir")
        evidence_path = Path(str(evidence_dir)) if evidence_dir else None
        if evidence_path:
            evidence_path.mkdir(parents=True, exist_ok=True)
        def fetch_detail_pair(row: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any] | None, str | None]:
            notice_id = str(row["id_edicte"])
            detail_url = f"{API}/edictes/{notice_id}?ens={ENS}&locale=ca"
            with requests.Session() as detail_session:
                detail_response = detail_session.get(detail_url, headers=headers, timeout=20)
                detail_response.raise_for_status()
                detail = detail_response.json()
                evidence_url = f"{API}/edictes/{notice_id}/evidencia?ens={ENS}"
                evidence_response = detail_session.get(evidence_url, headers=headers, timeout=20)
                evidence_response.raise_for_status()
                evidence = evidence_response.text
            return row, detail, evidence

        with ThreadPoolExecutor(max_workers=12) as executor:
            futures = {executor.submit(fetch_detail_pair, row): row for row in rows}
            for future in as_completed(futures):
                row = futures[future]
                notice_id = str(row["id_edicte"])
                try:
                    _, detail, evidence = future.result()
                except Exception:
                    truncated = True
                    output_by_id[notice_id] = parse_notice(row)
                    continue
                if evidence_path:
                    (evidence_path / f"etauler_notice_{notice_id}.json").write_text(
                        json.dumps(detail, ensure_ascii=False, indent=2), encoding="utf-8")
                    (evidence_path / f"etauler_evidence_{notice_id}.xml").write_text(evidence, encoding="utf-8")
                output_by_id[notice_id] = parse_notice(row, detail, evidence)
        output = [output_by_id[str(row["id_edicte"])] for row in rows]
        return BoardResult(board_url=board_url, anuncios=output, clicks=max(0, pages - 2), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        row = {
            "id": "vilanova-de-bellpuig-rpuc-261282",
            "municipio": "Vilanova de Bellpuig", "codigo_ine": INE,
            "titulo": "Pla d'Ordenació Urbanística Municipal (POUM) de Vilanova de Bellpuig",
            "tipo": "planeamiento_urbanistico", "fecha": None,
            "url": URBANISM_URL, "url_documento": POUM_URL,
            "source": "ayuntamiento", "origen": "planejament_municipal_rpuc",
            "publication_ready": False,
            "geometry_status": "El registro RPUC enlazado no se ha convertido aquí en geometría.",
        }
        return self._write(Path(out_jsonl), [row])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
