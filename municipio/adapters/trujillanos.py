"""Reader for Trujillanos' official Diputación de Badajoz notice board."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

DEFAULT_BOARD = (
    "https://accede.dip-badajoz.es/portal/noEstatica.do?ent_id=43&idioma=1"
    "&opc_id=268&pes_cod=6"
)
API_PATH = "/sede/tablonElectronico.do"
DATE_FORMATS = ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y")


def _iso_date(raw: str | None) -> str | None:
    if not raw:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(raw.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return None


def parse_notice(document: dict[str, Any], section: str, board_url: str) -> dict[str, Any]:
    """Convert one public board document to the shared announcement shape."""
    doc_id = str(document.get("docId") or "").strip()
    verification = str(document.get("docUrl") or "").replace("&amp;", "&")
    source_url = urljoin(board_url, verification) if verification else board_url
    identity = doc_id or str(document.get("docCveCodificado") or document.get("docCve") or "")
    if not identity:
        identity = hashlib.sha256(json.dumps(document, sort_keys=True).encode()).hexdigest()
    title = str(document.get("docNom") or "").strip()
    if not title:
        title = f"Documento del tablón {identity}"
    row: dict[str, Any] = {
        "id": f"trujillanos-accede-{identity}",
        "fuente": "tablón virtual municipal",
        "sede": "accede.dip-badajoz.es",
        "documento_id": doc_id or None,
        "titulo": title,
        "url": source_url,
        "url_fuente": board_url,
        "seccion": section,
        "categoria": None,
        "procedimiento": None,
        "fecha_publicacion": _iso_date(document.get("docFpu")),
        "fecha_fin": None,
        "expediente": None,
        "descripcion": None,
        "adjuntos": [{"titulo": title, "url": source_url}] if verification else [],
        "codigo_verificacion": document.get("docCve") or None,
        "codigo_documento": document.get("docCveCodificado") or None,
        "metadatos_fuente": {
            "fecha_publicacion_original": document.get("docFpu") or None,
            "fecha_caducidad_original": document.get("docFca") or None,
            "codigo_verificacion": document.get("docCve") or None,
            "codigo_documento": document.get("docCveCodificado") or None,
            "codigo_verificacion_documental": document.get("codVerif") or None,
        },
    }
    return row


def parse_expedient(expedient: dict[str, Any], section: str, board_url: str) -> dict[str, Any]:
    exp_id = str(expedient.get("idExp") or "").strip()
    identity = exp_id or hashlib.sha256(json.dumps(expedient, sort_keys=True).encode()).hexdigest()
    number = "/".join(str(expedient.get(key) or "").strip() for key in ("anno", "codigo")).strip("/")
    title = str(expedient.get("nombre") or "").strip() or f"Expediente municipal {number or identity}"
    source_url = board_url
    return {
        "id": f"trujillanos-accede-exp-{identity}",
        "fuente": "tablón virtual municipal",
        "sede": "accede.dip-badajoz.es",
        "documento_id": None,
        "titulo": title,
        "url": source_url,
        "url_fuente": board_url,
        "seccion": section,
        "categoria": expedient.get("tipoDes") or None,
        "procedimiento": expedient.get("tipoDes") or None,
        "fecha_publicacion": _iso_date(expedient.get("fechaPublicacion")),
        "fecha_fin": _iso_date(expedient.get("fechaCaducidad")),
        "expediente": number or None,
        "descripcion": expedient.get("descripcion") or None,
        "adjuntos": [],
        "metadatos_fuente": {
            key: expedient.get(key)
            for key in ("estadoDes", "fechaCreacion", "fechaFin", "fechaPublicacion", "fechaCaducidad", "tipoDes")
            if expedient.get(key) not in (None, "")
        },
    }


class TrujillanosAyuntamientoAdapter(AyuntamientoAdapter):
    """Read all public documents exposed in every section of the municipal board."""

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public municipal licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl, "No verified public municipal planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _write_empty(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def read_anuncios(self, board_url: str) -> BoardResult:
        session = requests.Session()
        response = session.get(board_url, timeout=30, headers={"User-Agent": "homes-municipio-trujillanos/1.0"})
        response.raise_for_status()
        page_url = response.url
        if urlparse(page_url).hostname != urlparse(board_url).hostname:
            raise ValueError(f"Unexpected board redirect: {page_url}")
        soup = BeautifulSoup(response.content, "html.parser")
        token = soup.select_one('[name="CSRFToken"]')
        if token is None or not token.get("value"):
            raise ValueError("Board page did not expose a CSRF token")
        query = parse_qs(urlparse(board_url).query)
        ent_id = (query.get("ent_id") or ["43"])[0]
        opc_id = (query.get("opc_id") or ["268"])[0]
        api_url = urljoin(board_url, API_PATH)
        headers = {
            "User-Agent": "homes-municipio-trujillanos/1.0",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": page_url,
        }

        def consult(section: str) -> dict[str, Any]:
            result = session.post(
                api_url,
                data={
                    "opcion": "consultar",
                    "opc_id": opc_id,
                    "ent_id": ent_id,
                    "subseccion": section,
                    "CSRFToken": token.get("value"),
                },
                timeout=30,
                headers=headers,
            )
            result.raise_for_status()
            payload = result.json()
            if not isinstance(payload, dict) or payload.get("error"):
                raise ValueError(f"Board API returned an invalid response for {section}")
            return payload

        root = consult("TABLONVIRTUAL")
        queue = list(root.get("listaSubsecciones") or [])
        if not queue and not (root.get("listaDocumentos") or root.get("listaExpedientes")):
            raise ValueError("Board API did not expose a list or confirm that the board is empty")
        pending: list[tuple[str, str]] = []
        seen_sections: set[str] = set()
        for section in queue:
            code = str(section.get("cod") or "").strip()
            name = str(section.get("nombre") or code).strip()
            if code:
                pending.append((code, name))

        records: dict[str, dict[str, Any]] = {}
        calls = 1
        truncated = False
        while pending:
            code, name = pending.pop(0)
            if code in seen_sections:
                continue
            if len(seen_sections) >= 100:
                truncated = True
                break
            seen_sections.add(code)
            try:
                payload = consult(code)
                calls += 1
            except Exception:
                truncated = True
                continue
            for child in payload.get("listaSubsecciones") or []:
                child_code = str(child.get("cod") or "").strip()
                child_name = str(child.get("nombre") or child_code).strip()
                if child_code and child_code not in seen_sections:
                    pending.append((child_code, child_name))
            for document in payload.get("listaDocumentos") or []:
                row = parse_notice(document, name, board_url)
                records.setdefault(row["id"], row)
            for expedient in payload.get("listaExpedientes") or []:
                if not isinstance(expedient, dict) or not expedient.get("idExp"):
                    truncated = True
                    continue
                row = parse_expedient(expedient, name, board_url)
                records.setdefault(row["id"], row)
                try:
                    detail_response = session.post(
                        api_url,
                        data={
                            "opcion": "verDetalleExpediente",
                            "opc_id": opc_id,
                            "subseccion": code,
                            "expId": expedient["idExp"],
                            "CSRFToken": token.get("value"),
                        },
                        timeout=30,
                        headers=headers,
                    )
                    detail_response.raise_for_status()
                    detail = detail_response.json()
                    if not isinstance(detail, dict) or detail.get("error"):
                        raise ValueError("Invalid expediente detail")
                    calls += 1
                    for document in detail.get("listaDocumentos") or []:
                        doc_row = parse_notice(document, name, board_url)
                        doc_row["expediente"] = row["expediente"]
                        doc_row["procedimiento"] = expedient.get("tipoDes") or None
                        records.setdefault(doc_row["id"], doc_row)
                except Exception:
                    truncated = True
        return BoardResult(board_url=board_url, anuncios=list(records.values()), clicks=calls, truncated=truncated)
