"""Complete current and public-history capture from the AOC e-TAULER."""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode
from xml.etree import ElementTree

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

INE_EACAT = "816530008"
BASE = "https://tauler.seu-e.cat"
BOARD_URL = f"{BASE}/v2/inici?idEns={INE_EACAT}"
LIST_PAGE_SIZE = 25
MAX_PAGES = 100
USER_AGENT = "homes-municipio-la-pobla-de-claramunt/1.0"


def _iso(value: Any) -> str | None:
    if not value:
        return None
    raw = str(value).strip()
    for pattern in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, pattern).date().isoformat()
        except ValueError:
            pass
    return None


def _api_get_json(url: str, *, timeout: float = 30) -> dict[str, Any]:
    response = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT})
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return data


def _api_post_json(url: str, payload: dict[str, Any], *, timeout: float = 30) -> dict[str, Any]:
    response = requests.post(
        url, json=payload, timeout=timeout,
        headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"},
    )
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, dict):
        raise ValueError(f"Expected a JSON object from {url}")
    return data


def parse_notice(item: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize one e-TAULER list/detail pair without inferring missing values."""
    detail = detail or {}
    notice_id = str(item.get("id_edicte") or detail.get("id_edicte") or "").strip()
    if not notice_id:
        raise ValueError("e-TAULER notice is missing id_edicte")
    title = str(detail.get("titol") or item.get("titol") or "").strip()
    if not title:
        raise ValueError(f"e-TAULER notice {notice_id} is missing title")
    classifications = detail.get("classificacions") or item.get("classificacions") or []
    classifications = [x for x in classifications if isinstance(x, dict)]
    subject = next((x for x in classifications if x.get("concepte") == "Matèries"), {})
    document_type = next((x for x in classifications if x.get("concepte") == "Tipus de documents"), {})
    origin = next((x for x in classifications if x.get("concepte") == "Procedència"), {})
    documents = []
    for doc in detail.get("documents") or []:
        if not isinstance(doc, dict):
            continue
        for field in ("uuidEdicte", "uuidDiligencia"):
            uuid = doc.get(field)
            if uuid:
                documents.append({
                    "tipo": "edicte" if field == "uuidEdicte" else "diligencia",
                    "url": f"{BASE}/api/documents/{uuid}/info?ens={INE_EACAT}",
                    "documento_id": str(uuid),
                })
    attachments = []
    for attachment in detail.get("adjunts") or []:
        if isinstance(attachment, dict):
            attachments.append({
                "titulo": attachment.get("descripcio") or attachment.get("titol"),
                "url": attachment.get("url"),
                "documento_id": attachment.get("uuid"),
                "raw": attachment,
            })
    references = [x for x in (detail.get("referencies") or []) if isinstance(x, dict)]
    return {
        "id": f"etauler-lapobladeclaramunt-{notice_id}",
        "fuente": "etauler",
        "sede": "tauler.seu-e.cat",
        "documento_id": notice_id,
        "url": f"{BASE}/detall?idEns={INE_EACAT}&idEdicte={notice_id}",
        "titulo": title,
        "descripcion": str(detail.get("descripcio") or item.get("descripcio") or "").strip() or None,
        "fecha_publicacion": _iso(detail.get("data_publicacio") or item.get("data_publicacio")),
        "fecha_fin": _iso(detail.get("data_retirada") or item.get("data_retirada")),
        "expediente": None,
        "categoria": subject.get("categoria"),
        "subcategoria": subject.get("subcategoria"),
        "procedimiento": document_type.get("subcategoria") or document_type.get("categoria"),
        "procedencia": origin.get("categoria"),
        "clasificaciones": classifications,
        "estado_fuente": list(item.get("tags") or detail.get("tags") or []),
        "documentos": documents,
        "adjuntos": attachments,
        "referencias": references,
        "evidencia_url": f"{BASE}/api/edictes/{notice_id}/evidencia?ens={INE_EACAT}",
        "raw": {"lista": item, "detalle": detail},
    }


def _parse_evidence(xml: str) -> dict[str, str]:
    """Extract explicit expediente and original file name from signed evidence XML."""
    result: dict[str, str] = {}
    try:
        root = ElementTree.fromstring(xml)
    except ElementTree.ParseError:
        return result
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] != "Parametre":
            continue
        key = node.get("nom")
        value = (node.text or "").strip()
        if key == "EXPEDIENT" and value:
            result["expediente"] = value
        elif key == "FITXER" and value:
            result["archivo"] = value
    return result


class LaPoblaDeClaramuntAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.lapobladeclaramunt.cat")
        self._get_json: Callable[[str], dict[str, Any]] = _api_get_json
        self._post_json: Callable[[str, dict[str, Any]], dict[str, Any]] = _api_post_json

    @staticmethod
    def list_url(page: int, size: int = LIST_PAGE_SIZE) -> str:
        query = urlencode({"page": page, "size": size, "sort": "dataPublicacioEfectiva,desc",
                          "ens": INE_EACAT, "locale": "ca"})
        return f"{BASE}/api/edictes?{query}"

    def read_anuncios(self, board_url: str) -> BoardResult:
        del board_url  # the verified endpoint is fixed to this municipality's e-TAULER code
        rows: dict[str, dict[str, Any]] = {}
        pages = 0
        truncated = False
        details: dict[str, dict[str, Any]] = {}
        api_base = f"{BASE}/api"
        try:
            ens = self._get_json(f"{api_base}/ens/{INE_EACAT}")
            if ens.get("codiEns") != INE_EACAT:
                raise ValueError("e-TAULER returned an unexpected entity")
            for page in range(MAX_PAGES):
                payload = self._post_json(
                    self.list_url(page), {"state": "0"}
                )
                notices = payload.get("edictes")
                total = payload.get("totalEdictes")
                if not isinstance(notices, list) or not isinstance(total, int) or total < 0:
                    raise ValueError("e-TAULER returned an invalid notice page")
                pages += 1
                for item in notices:
                    if not isinstance(item, dict) or not item.get("id_edicte"):
                        truncated = True
                        continue
                    notice_id = str(item["id_edicte"])
                    rows.setdefault(notice_id, item)
                if len(rows) >= total:
                    break
                if not notices or len(rows) < (page + 1) * LIST_PAGE_SIZE:
                    truncated = True
                    break
            else:
                truncated = True
        except Exception:
            partial = [parse_notice(item) for item in rows.values()]
            return BoardResult(board_url=BOARD_URL, anuncios=partial, clicks=pages, truncated=True)

        # Detail endpoints expose the original classifications and document UUIDs.
        ids = list(rows)
        def fetch_detail(notice_id: str) -> tuple[str, dict[str, Any] | None]:
            url = f"{api_base}/edictes/{notice_id}?ens={INE_EACAT}&locale=ca"
            try:
                return notice_id, self._get_json(url)
            except Exception:
                return notice_id, None

        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(fetch_detail, notice_id) for notice_id in ids]
            for future in as_completed(futures):
                notice_id, detail = future.result()
                if detail is None:
                    truncated = True
                else:
                    details[notice_id] = detail

        result = [parse_notice(rows[notice_id], details.get(notice_id)) for notice_id in ids]

        # Evidence XML is a signed public source for expediente and source filename.
        # Keep network work bounded while avoiding one serial request per archive row.
        def fetch_evidence(rec: dict[str, Any]) -> tuple[str, dict[str, str]]:
            try:
                response = requests.get(rec["evidencia_url"], timeout=30,
                                        headers={"User-Agent": USER_AGENT})
                response.raise_for_status()
                return rec["documento_id"], _parse_evidence(response.text)
            except Exception:
                return rec["documento_id"], {}

        with ThreadPoolExecutor(max_workers=8) as pool:
            evidence_futures = [pool.submit(fetch_evidence, rec) for rec in result
                                if rec["documento_id"] in details]
            evidence_by_id = {}
            for future in as_completed(evidence_futures):
                notice_id, info = future.result()
                evidence_by_id[notice_id] = info
        for rec in result:
            info = evidence_by_id.get(rec["documento_id"], {})
            rec.update({k: info[k] for k in ("expediente", "archivo") if k in info})
        return BoardResult(board_url=BOARD_URL, anuncios=result, clicks=pages, truncated=truncated)

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
