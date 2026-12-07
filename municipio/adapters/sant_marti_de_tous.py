"""Public AOC e-Tauler reader for Sant Martí de Tous.

The official e-Tauler API exposes the active notices and a separate historical
archive. Both are captured without category or date filters.
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import local
from typing import Any
from urllib.parse import urlencode

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

ENS_ID = "822640003"
BOARD_URL = f"https://tauler.seu-e.cat/inici?idEns={ENS_ID}"
API_ROOT = "https://tauler.seu-e.cat/api"
RPUC_ROOT = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta"
RPUC_APP = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html"
PAGE_SIZE = 25
REQUEST_TIMEOUT = 30


def _iso_date(value: Any) -> str | None:
    """Normalize documented API date values, without filling missing dates."""
    if not value:
        return None
    text = str(value).strip()
    if len(text) == 10 and text[4:5] == "-" and text[7:8] == "-":
        return text
    if len(text) == 10 and text[2:3] == "/" and text[5:6] == "/":
        day, month, year = text.split("/")
        return f"{year}-{month}-{day}"
    return None


def _record(item: dict[str, Any], ens_id: str = ENS_ID) -> dict[str, Any]:
    """Map one unfiltered e-Tauler API row to the shared notice record shape."""
    notice_id = str(item.get("id_edicte") or "").strip()
    if not notice_id:
        raise ValueError("e-Tauler notice row has no id_edicte")
    classifications = item.get("classificacions") or []
    source_url = f"https://tauler.seu-e.cat/detall?idEns={ens_id}&idEdicte={notice_id}"
    return {
        "id": f"aoc-etauler-{ens_id}-{notice_id}",
        "fuente": "aoc_etauler",
        "ens_id": ens_id,
        "documento_id": notice_id,
        "url": source_url,
        "titulo": item.get("titol") or "",
        "descripcion": item.get("descripcio") or "",
        "fecha_publicacion": _iso_date(item.get("data_publicacio")),
        "fecha_fin": _iso_date(item.get("data_retirada")),
        "categoria": [
            {key: cls.get(key) for key in ("concepte", "categoria", "subcategoria") if cls.get(key)}
            for cls in classifications
        ],
        "clasificaciones_originales": classifications,
        "estado_publicacion": list(item.get("tags") or []),
        "adjuntos": [],
        "url_evidencia": f"{API_ROOT}/edictes/{notice_id}/evidencia?ens={ens_id}",
    }


def parse_page(payload: dict[str, Any], ens_id: str = ENS_ID) -> list[dict[str, Any]]:
    """Parse one API page; exposed for deterministic parser tests."""
    rows = payload.get("edictes")
    if not isinstance(rows, list):
        raise ValueError("e-Tauler response has no edictes list")
    return [_record(item, ens_id) for item in rows]


def parse_project_record(item: dict[str, Any], detail: dict[str, Any]) -> dict[str, Any]:
    """Map one RPUC planning entry using only its explicit official metadata."""
    codint_exp = str(detail.get("codintExp") or item.get("codi") or "").strip()
    if not codint_exp:
        raise ValueError("RPUC result has no stable expediente identifier")
    documents = [
        {
            "titulo": doc.get("nomDocument"),
            "documento_id": doc.get("idDocument"),
            "url": (
                f"{RPUC_ROOT}/documents?documentId={doc['idDocument']}"
                "&downloadType=inline&idioma=ca"
            ) if doc.get("idDocument") is not None else None,
        }
        for doc in (detail.get("documents") or [])
    ]
    return {
        "id": f"rpuc-08226-{codint_exp}",
        "municipio": "Sant Martí de Tous",
        "codigo_ine": "08226",
        "titulo": (detail.get("tema") or item.get("tema") or
                   detail.get("tipologiaCA") or item.get("instrumentca") or "").strip(),
        "tipo": (detail.get("tipologiaCA") or item.get("instrumentca") or "").strip(),
        "fase": None,
        "vigencia": detail.get("vigencia") or item.get("vigencia"),
        "fecha": None,
        "fecha_aprob": _iso_date(detail.get("dataAprovacio")),
        "fecha_publicacion": _iso_date(detail.get("dataPublicacio")),
        "expediente": detail.get("numComplet") or item.get("nomComplet"),
        "url": f"{RPUC_APP}#/consulta/detallExpedient/{codint_exp}",
        "url_api": f"{RPUC_ROOT}/detall?codiExpedient={codint_exp}&idioma=ca&cercaPublic=false",
        "source": "ayuntamiento",
        "origen": "RPUC",
        "descripcion": detail.get("tema") or item.get("tema"),
        "documentos": documents,
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "RPUC record exposes no verified project geometry",
    }


class SantMartiDeTousAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.tous.cat")
        self.session_factory = requests.Session

    @staticmethod
    def _detail(session: Any, row: dict[str, Any]) -> bool:
        """Enrich a board row with source detail, files and signed evidence data."""
        detail_url = f"{API_ROOT}/edictes/{row['documento_id']}?ens={ENS_ID}&locale=ca"
        row["url_detalle_api"] = detail_url
        detail_complete = True
        try:
            response = session.get(detail_url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            detail = response.json()
            row["referencias"] = detail.get("referencies") or []
            row["procedimiento"] = detail.get("procediment")
            row["esmena"] = detail.get("esmena")
            row["esmenat"] = detail.get("esmenat")
            for kind in ("documents", "adjunts"):
                for doc in detail.get(kind) or []:
                    doc_uuid = doc.get("uuidEdicte") or doc.get("uuid") or doc.get("uuidDocument")
                    if not doc_uuid:
                        continue
                    row["adjuntos"].append({
                        "tipo": kind,
                        "documento_id": doc_uuid,
                        "url": f"{API_ROOT}/documents/{doc_uuid}/info?ens={ENS_ID}",
                    })
        except requests.HTTPError as exc:
            detail_complete = False
            response = getattr(exc, "response", None)
            row["detalle_estado"] = "no_visible" if getattr(response, "status_code", None) == 403 else "error"
        except (requests.RequestException, ValueError, TypeError, AttributeError):
            detail_complete = False
            row["detalle_estado"] = "error"
        # The signed evidence is a public, source-hosted record carrying the
        # certified file name and expediente where present.
        try:
            evidence = session.get(row["url_evidencia"], timeout=REQUEST_TIMEOUT)
            evidence.raise_for_status()
            root = ET.fromstring(evidence.content)
            params = {node.get("nom"): (node.text or "").strip()
                      for node in root.iter() if node.tag.endswith("Parametre")}
            if params.get("EXPEDIENT"):
                row["expediente"] = params["EXPEDIENT"]
            if params.get("FITXER"):
                row["fichero"] = params["FITXER"]
        except (requests.RequestException, ET.ParseError, ValueError, TypeError, AttributeError):
            pass
        return detail_complete

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read every page of the active list and exposed historical archive."""
        session = self.session_factory()
        session.headers.update({"User-Agent": "homes-municipio-sant-marti-de-tous/1.0"})
        captured: dict[str, dict[str, Any]] = {}
        pages_visited = 0
        truncated = False
        # State 1 is active and state 2 is the e-Tauler historical archive.
        # No categories, search terms or dates are supplied.
        for state in ("1", "2"):
            page = 0
            expected_pages: int | None = None
            while expected_pages is None or page < expected_pages:
                params = {
                    "ens": ENS_ID,
                    "locale": "ca",
                    "page": page,
                    "size": PAGE_SIZE,
                    "sort": "dataPublicacioEfectiva,desc",
                }
                url = f"{API_ROOT}/edictes?{urlencode(params)}"
                try:
                    response = session.post(
                        url,
                        json={"conceptes": [], "cerca": "", "destacat": False, "state": state},
                        timeout=REQUEST_TIMEOUT,
                    )
                    response.raise_for_status()
                    payload = response.json()
                    if not isinstance(payload, dict) or not isinstance(payload.get("totalPages"), int):
                        raise ValueError("e-Tauler page response lacks totalPages")
                    rows = parse_page(payload)
                except (requests.RequestException, ValueError, TypeError, KeyError):
                    truncated = True
                    break
                pages_visited += 1
                if expected_pages is None:
                    expected_pages = payload["totalPages"]
                    if expected_pages < 1 and payload.get("totalEdictes", 0) > 0:
                        truncated = True
                        break
                if page >= expected_pages or (not rows and page < expected_pages):
                    truncated = True
                    break
                for row in rows:
                    captured.setdefault(row["id"], row)
                page += 1

        thread_state = local()

        def enrich(row: dict[str, Any]) -> bool:
            if not hasattr(thread_state, "session"):
                thread_state.session = self.session_factory()
                thread_state.session.headers.update(
                    {"User-Agent": "homes-municipio-sant-marti-de-tous/1.0"}
                )
            return self._detail(thread_state.session, row)

        # A small fixed pool keeps a 700+ notice archive practical to refresh.
        with ThreadPoolExecutor(max_workers=8) as pool:
            details_complete = all(list(pool.map(enrich, captured.values())))

        return BoardResult(
            board_url=board_url,
            anuncios=list(captured.values()),
            clicks=pages_visited,
            truncated=truncated or not details_complete,
        )

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        session = self.session_factory()
        session.headers.update({"User-Agent": "homes-municipio-sant-marti-de-tous/1.0"})
        rows: dict[str, dict[str, Any]] = {}
        first_record = 0
        total: int | None = None
        page_size = 10
        while total is None or first_record < total:
            response = session.get(
                f"{RPUC_ROOT}/basica",
                params={
                    "municipi": "08226", "idioma": "ca", "firstRecord": first_record,
                    "rpp": page_size, "sortDirection": "desc",
                },
                timeout=REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            payload = response.json()
            items = payload.get("llistat")
            if not isinstance(items, list) or not isinstance(payload.get("totals"), int):
                raise ValueError("RPUC response lacks llistat or totals")
            total = payload["totals"]
            for item in items:
                code = item.get("codintExp") or item.get("codi")
                if not code:
                    raise ValueError("RPUC list record has no codi")
                detail_response = session.get(
                    f"{RPUC_ROOT}/detall",
                    params={"codiExpedient": code, "idioma": "ca", "cercaPublic": "false"},
                    timeout=REQUEST_TIMEOUT,
                )
                detail_response.raise_for_status()
                detail = detail_response.json()
                record = parse_project_record(item, detail)
                rows.setdefault(record["id"], record)
            if not items and first_record < total:
                raise ValueError("RPUC pagination ended before total record count")
            first_record += len(items)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows.values()),
            encoding="utf-8",
        )
        return {
            "status": "ok", "rows": len(rows), "source": f"{RPUC_ROOT}/basica",
            "pages": (first_record + page_size - 1) // page_size,
            "publication_ready": False,
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(out_jsonl: Path, reason: str) -> dict[str, Any]:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}
