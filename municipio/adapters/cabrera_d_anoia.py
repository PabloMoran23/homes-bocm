"""Cabrera d'Anoia public notices and RPUC planning inventory."""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_HOST = "https://tauler.seu-e.cat"
DEFAULT_BOARD_ID = "802880001"
RPUC_ROOT = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta"
RPUC_SEARCH_URL = f"{RPUC_ROOT}/basica"
RPUC_DETAIL_URL = f"{RPUC_ROOT}/detall"
RPUC_REFERENCE_URL = (
    "https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html"
    "#/consulta/cercaPublic?municipiSel=08028&reqCode=cerca"
)
PAGE_SIZE = 25


def _iso(value: Any) -> str | None:
    if not value:
        return None
    value = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S.%f"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _category_fields(
    classifications: list[dict[str, Any]],
) -> tuple[str | None, str | None, str | None]:
    category = None
    provenance = None
    document_type = None
    for item in classifications:
        concept = str(item.get("concepte") or "").casefold()
        value = " / ".join(
            str(item[key]).strip()
            for key in ("categoria", "subcategoria")
            if item.get(key)
        ) or None
        if concept == "matèries":
            category = value
        elif concept == "procedència":
            provenance = value
        elif concept == "tipus de documents":
            document_type = value
    return category, provenance, document_type


def _detail_url(board_id: str, notice_id: str) -> str:
    return f"{BOARD_HOST}/detall?{urlencode({'idEns': board_id, 'idEdicte': notice_id})}"


def parse_notice(listing: dict[str, Any], detail: dict[str, Any] | None, board_id: str) -> dict[str, Any]:
    """Normalize one unfiltered e-Tauler list record plus its public detail."""
    detail = detail or {}
    classifications = detail.get("classificacions") or listing.get("classificacions") or []
    if not isinstance(classifications, list):
        classifications = []
    category, provenance, document_type = _category_fields(classifications)
    notice_id = str(listing.get("id_edicte") or detail.get("id_edicte") or "").strip()
    if not notice_id:
        raise ValueError("e-Tauler record has no id_edicte")
    dates = {
        "fecha_publicacion": _iso(listing.get("data_publicacio") or detail.get("data_publicacio")),
        "fecha_fin": _iso(listing.get("data_retirada") or detail.get("data_retirada")),
    }
    attachments: list[str] = []
    for item in detail.get("adjunts") or []:
        if not isinstance(item, dict):
            continue
        link = item.get("url") or item.get("urlDocument") or item.get("enllac")
        if link:
            attachments.append(urljoin(BOARD_HOST, str(link)))
    # Documents are resolved from the official document-info endpoint by the reader.
    document_ids = [
        str(item["uuidEdicte"])
        for item in detail.get("documents") or []
        if isinstance(item, dict) and item.get("uuidEdicte")
    ]
    return {
        "id": f"aoc-etau-{board_id}-{notice_id}",
        "fuente": "aoc_etauler",
        "sede": BOARD_HOST,
        "documento_id": notice_id,
        "expediente": notice_id,
        "url": _detail_url(board_id, notice_id),
        "source_url": _detail_url(board_id, notice_id),
        "titulo": str(detail.get("titol") or listing.get("titol") or "").strip(),
        **dates,
        "categoria": category,
        "procedencia_fuente": provenance,
        "tipo_documento_fuente": document_type,
        "procedimiento": None,
        "descripcion": str(detail.get("descripcio") or listing.get("descripcio") or "").strip() or None,
        "classificacions": classifications,
        "estado_fuente": list(detail.get("tags") or listing.get("tags") or []),
        "documentos_fuente": document_ids,
        "adjuntos": list(dict.fromkeys(attachments)),
        "referencias": detail.get("referencies") or [],
    }


def parse_planning_record(row: dict[str, Any], detail: dict[str, Any] | None = None) -> dict[str, Any]:
    """Produce a project inventory row from one municipality-scoped RPUC record."""
    detail = detail or {}
    code = str(row.get("codi") or detail.get("codintExp") or "").strip()
    if not code:
        raise ValueError("RPUC record has no codi")
    title = str(detail.get("tema") or row.get("tema") or row.get("instrumentca") or "").strip()
    source_url = (
        "https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html"
        f"#/consulta/detallExpedient/{code}"
    )
    documents = [
        {
            "id": str(doc.get("idDocument")),
            "nombre": doc.get("nomDocument"),
            "url": f"{RPUC_ROOT}/documents?{urlencode({'documentId': doc.get('idDocument'), 'downloadType': 'pdf', 'idioma': 'ca'})}",
        }
        for doc in detail.get("documents") or []
        if isinstance(doc, dict) and doc.get("idDocument")
    ]
    return {
        "id": f"rpuc-cabrera-d-anoia-{code}",
        "municipio": "Cabrera d'Anoia",
        "codigo_ine": "08028",
        "titulo": title,
        "tipo": detail.get("tipologiaCA") or row.get("instrumentca"),
        "expediente": detail.get("numComplet") or row.get("nomComplet"),
        "fecha_aprob": _iso(detail.get("dataAprovacio")),
        "fecha_publicacion": _iso(detail.get("dataPublicacio") or row.get("data")),
        "url": source_url,
        "source_url": RPUC_REFERENCE_URL,
        "source": "RPUC Generalitat de Catalunya",
        "rang": detail.get("rang"),
        "vigencia": row.get("vigencia"),
        "documentos": documents,
        "publication_ready": False,
        "geometry_status": "unavailable",
    }


class CabreraDAnoiaAyuntamientoAdapter(AyuntamientoAdapter):
    def _session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update({
            "User-Agent": "homes-municipio-cabrera-d-anoia/1.0",
            "Accept": "application/json, text/plain, */*",
            "Origin": BOARD_HOST,
            "Referer": f"{BOARD_HOST}/inici?idEns={self.config.get('board_id', DEFAULT_BOARD_ID)}",
        })
        return session

    def read_anuncios(self, board_url: str) -> BoardResult:
        board_id = str(self.config.get("board_id") or DEFAULT_BOARD_ID)
        session = self._session()
        timeout = float(self.config.get("request_timeout", 45))
        # Open the public board first to verify the configured official entry point.
        landing = session.get(board_url, timeout=timeout)
        landing.raise_for_status()
        api = f"{BOARD_HOST}/api"
        params = {
            "size": PAGE_SIZE,
            "sort": "dataPublicacioEfectiva,desc",
            "ens": board_id,
            "locale": "ca",
        }
        notices: dict[str, dict[str, Any]] = {}
        seen_pages: set[tuple[int, tuple[str, ...]]] = set()
        truncated = False
        total: int | None = None
        page = 0
        pages = 0
        while True:
            response = session.get(
                f"{api}/edictes", params={**params, "page": page}, timeout=timeout
            )
            response.raise_for_status()
            payload = response.json()
            records = payload.get("edictes")
            if not isinstance(records, list) or not isinstance(payload.get("totalEdictes"), int):
                raise ValueError("e-Tauler response missing edictes/totalEdictes")
            total = payload["totalEdictes"]
            pages += 1
            ids = tuple(str(row.get("id_edicte") or "") for row in records)
            key = (page, ids)
            if key in seen_pages:
                truncated = True
                break
            seen_pages.add(key)
            if not records and len(notices) < total:
                truncated = True
                break
            for row in records:
                if row.get("id_edicte"):
                    notices.setdefault(str(row["id_edicte"]), row)
            if len(notices) >= total:
                break
            if not records or page >= 999:
                truncated = True
                break
            page += 1

        def capture_one(item: tuple[str, dict[str, Any]]) -> tuple[dict[str, Any], bool]:
            notice_id, listing = item
            worker = self._session()
            partial = False
            detail = None
            try:
                response = worker.get(
                    f"{api}/edictes/{notice_id}",
                    params={"ens": board_id, "locale": "ca"}, timeout=timeout,
                )
                response.raise_for_status()
                detail = response.json()
            except (requests.RequestException, ValueError):
                partial = True
            rec = parse_notice(listing, detail, board_id)
            if detail is not None:
                for doc_id in rec["documentos_fuente"]:
                    try:
                        doc_response = worker.get(
                            f"{api}/documents/{doc_id}/info", params={"ens": board_id}, timeout=timeout
                        )
                        doc_response.raise_for_status()
                        doc = doc_response.json()
                        if doc.get("url"):
                            rec["adjuntos"].append(str(doc["url"]))
                    except (requests.RequestException, ValueError):
                        partial = True
                rec["adjuntos"] = list(dict.fromkeys(rec["adjuntos"]))
            return rec, partial

        entries = list(notices.items())
        with ThreadPoolExecutor(max_workers=8) as pool:
            captured = list(pool.map(capture_one, entries))
        output = [rec for rec, _ in captured]
        truncated = truncated or any(partial for _, partial in captured)
        if total is None or len(notices) != total:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=output, clicks=max(0, pages - 1), truncated=truncated)

    def _planning_records(self) -> list[dict[str, Any]]:
        session = self._session()
        timeout = float(self.config.get("request_timeout", 45))
        response = session.get(
            RPUC_SEARCH_URL,
            params={"municipi": "08028", "idioma": "ca"},
            timeout=timeout,
        )
        response.raise_for_status()
        payload = response.json()
        rows = payload.get("llistat") or []
        # The public search can return cross-municipal rows; retain exact local entries only.
        local_rows = [row for row in rows if str(row.get("municipi") or "").casefold() == "cabrera d'anoia"]
        output = []
        for row in local_rows:
            detail_response = session.get(
                RPUC_DETAIL_URL,
                params={"codiExpedient": row.get("codi"), "idioma": "ca", "cercaPublic": "false"},
                timeout=timeout,
            )
            detail_response.raise_for_status()
            output.append(parse_planning_record(row, detail_response.json()))
        return output

    @staticmethod
    def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning_records()
        self._write_jsonl(out_jsonl, rows)
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "source_url": RPUC_REFERENCE_URL}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        result = self.backfill_proyectos(out_jsonl)
        Path(state_path).parent.mkdir(parents=True, exist_ok=True)
        Path(state_path).write_text(json.dumps({"source_url": RPUC_REFERENCE_URL, "rows": result["count"]}, indent=2), encoding="utf-8")
        return result

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write_jsonl(out_jsonl, [])
        return {"count": 0, "disabled": True, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
