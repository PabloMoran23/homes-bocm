"""Public AOC e-TAULER capture for El Perelló (Tarragona)."""
from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from threading import local
from typing import Any
from urllib.parse import urlencode

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "4310420002"
BOARD_URL = f"https://tauler.seu-e.cat/inici?idEns={ENS_ID}"
API = "https://tauler.seu-e.cat/api"
PAGE_SIZE = 100
MAX_PAGES = 100
DETAIL_WORKERS = 12
USER_AGENT = "homes-municipio-anuncios/1.0"
_thread_state = local()


def _json(response):
    response.raise_for_status()
    value = response.json()
    if not isinstance(value, dict):
        raise ValueError("e-TAULER API returned a non-object response")
    return value


def _classifications(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []
    return [
        {key: str(item.get(key) or "") for key in ("concepte", "categoria", "subcategoria")}
        for item in value if isinstance(item, dict)
    ]


def _evidence_fields(xml_text: str) -> dict[str, str]:
    """Extract public, explicitly stated file and case metadata from signed evidence."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return {}
    fields = {}
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] != "Parametre":
            continue
        name = node.attrib.get("nom", "")
        value = (node.text or "").strip()
        if value and name in {"EXPEDIENT", "FITXER"}:
            fields["expediente" if name == "EXPEDIENT" else "archivo"] = value
    return fields


def parse_notice(item: dict[str, Any], detail: dict[str, Any] | None = None,
                 evidence: str = "", ens_id: str = ENS_ID) -> dict[str, Any]:
    """Map one list entry and its optional detail/evidence into the capture schema."""
    detail = detail or {}
    source_id = str(item.get("id_edicte") or detail.get("id_edicte") or "").strip()
    if not source_id:
        raise ValueError("e-TAULER notice is missing id_edicte")
    title = str(detail.get("titol") or item.get("titol") or "").strip()
    identity = f"{ens_id}:{source_id}"
    classes = _classifications(detail.get("classificacions") or item.get("classificacions"))
    docs = detail.get("documents") or []
    attachments = []
    for doc in docs:
        uuid = str(doc.get("uuidDocument") or doc.get("uuidEdicte") or "").strip()
        if uuid:
            attachments.append({
                "url": f"{API}/documents/{uuid}/info?ens={ens_id}",
                "document_id": uuid,
            })
    rec = {
        "id": "aoc-etauler-" + hashlib.sha256(identity.encode()).hexdigest()[:24],
        "fuente": "aoc_etauler",
        "ens_id": ens_id,
        "documento_id": source_id,
        "url": f"https://tauler.seu-e.cat/detall?idEns={ens_id}&idEdicte={source_id}",
        "url_evidencia": f"{API}/edictes/{source_id}/evidencia?ens={ens_id}",
        "url_tablero": f"https://tauler.seu-e.cat/inici?idEns={ens_id}",
        "titulo": title,
        "descripcion": str(detail.get("descripcio") or item.get("descripcio") or "").strip(),
        "fecha_publicacion": item.get("data_publicacio") or None,
        "fecha_fin": item.get("data_retirada") or None,
        "categoria": classes[0]["categoria"] if classes else None,
        "procedimiento": " / ".join(filter(None, (
            classes[0]["concepte"], classes[0]["categoria"], classes[0]["subcategoria"]
        ))) if classes else None,
        "clasificaciones_originales": classes,
        "estado_original": ", ".join(item.get("tags") or detail.get("tags") or []),
        "adjuntos": attachments,
        "referencias": detail.get("referencies") or [],
        "anexos": detail.get("adjunts") or [],
    }
    rec.update(_evidence_fields(evidence))
    return rec


class ElPerelloAyuntamientoAdapter(AyuntamientoAdapter):
    """Read all active and historical e-TAULER notices without subject filters."""

    def __init__(self, slug: str, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://www.elperello.cat")
        self._session = (config or {}).get("session") or requests.Session()

    def _get_json(self, url: str) -> dict[str, Any]:
        # A session per worker keeps concurrent public GETs independent and
        # avoids sharing mutable cookies/connections across threads.
        session = self._session if hasattr(self._session, "pages") else getattr(_thread_state, "session", None)
        if session is None:
            session = requests.Session()
            _thread_state.session = session
        response = session.get(url, timeout=30, headers={"User-Agent": USER_AGENT})
        return _json(response)

    def _list_page(self, url: str, page: int, state: str) -> dict[str, Any]:
        params = urlencode({"page": page, "size": PAGE_SIZE, "sort": "dataPublicacioEfectiva,desc",
                            "ens": ENS_ID, "locale": "ca"})
        response = self._session.post(
            f"{API}/edictes?{params}",
            json={"conceptes": [], "cerca": "", "destacat": None, "state": state},
            timeout=30, headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"},
        )
        return _json(response)

    def read_anuncios(self, board_url: str) -> BoardResult:
        by_id: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False
        total_pages = None
        try:
            for page in range(MAX_PAGES):
                payload = self._list_page(board_url, page, "0")  # all states: active + historical
                pages_visited += 1
                items = payload.get("edictes")
                if not isinstance(items, list):
                    raise ValueError("e-TAULER page has no edictes list")
                total_pages = int(payload.get("totalPages") or 0)
                for item in items:
                    if not isinstance(item, dict) or not item.get("id_edicte"):
                        truncated = True
                        continue
                    by_id[str(item["id_edicte"])] = item
                if not items or page + 1 >= total_pages:
                    break
            else:
                truncated = True
            if total_pages is not None and pages_visited < total_pages:
                truncated = True
        except Exception:
            if not by_id:
                raise
            truncated = True

        def capture(pair):
            notice_id, item = pair
            try:
                detail = self._get_json(f"{API}/edictes/{notice_id}?ens={ENS_ID}&locale=ca")
                session = self._session if hasattr(self._session, "pages") else getattr(_thread_state, "session", requests.Session())
                evidence_response = session.get(
                    f"{API}/edictes/{notice_id}/evidencia?ens={ENS_ID}", timeout=30,
                    headers={"User-Agent": USER_AGENT},
                )
                evidence_response.raise_for_status()
                return parse_notice(item, detail, evidence_response.text), False
            except Exception:
                # The list record remains useful, but failed detail/evidence means
                # the capture is not complete according to the reader contract.
                return parse_notice(item), True
        with ThreadPoolExecutor(max_workers=DETAIL_WORKERS) as pool:
            captured = list(pool.map(capture, by_id.items()))
        records = [row for row, _failed in captured]
        truncated = truncated or any(failed for _row, failed in captured)
        return BoardResult(board_url=board_url, anuncios=records, clicks=max(0, pages_visited - 1), truncated=truncated)

    # Projects are intentionally disabled in the manifest: the municipal urbanism
    # page is a static information/model download page, not a reliable project feed.
    def backfill_proyectos(self, out_jsonl):
        raise NotImplementedError("No verified public planning notice feed")

    def update_proyectos(self, out_jsonl, state_path):
        raise NotImplementedError("No verified public planning notice feed")

    def backfill_licencias(self, out_jsonl):
        raise NotImplementedError("Licences are disabled")

    def update_licencias(self, out_jsonl, state_path):
        raise NotImplementedError("Licences are disabled")
