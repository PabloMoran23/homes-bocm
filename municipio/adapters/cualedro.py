"""Cualedro's official Xunta SIOTUGA planning inventory reader."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


INVENTORY_URL = "https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=32028"
SIOTUGA_ROOT = "https://siotuga.xunta.gal/siotuga/"
MUNICIPALITY = "Cualedro"
INE_CODE = "32028"
SOURCE_NAME = "xunta_de_galicia_siotuga"
PLANNING_CLASSES = (14, 13, 16, 18)


def parse_plan_rows(
    payload: list[dict[str, Any]], details: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Normalize SIOTUGA inventory rows without inferring missing dates."""
    details = details or {}
    rows: dict[str, dict[str, Any]] = {}
    for item in payload:
        document_id = str(item.get("id") or "").strip()
        title = str(item.get("docnome") or item.get("denominacion") or "").strip()
        if not document_id or not title:
            raise ValueError("SIOTUGA returned a planning item without id/title")
        detail = details.get(document_id, {})
        general = detail.get("datos_xerais") or {}
        title = str(general.get("denominacion") or title).strip()
        key = "cualedro-siotuga-" + hashlib.sha256(document_id.encode()).hexdigest()[:20]
        documents = []
        for element in detail.get("elementos") or []:
            for component in element.get("componentes") or []:
                path = str(component.get("pathesperado") or "").strip()
                if not path:
                    continue
                documents.append({
                    "titulo": str(component.get("descripcion") or element.get("description") or path).strip(),
                    "url": urljoin(
                        SIOTUGA_ROOT,
                        f"documentos/urbanismo/CUALEDRO/documents/{path}",
                    ),
                })
        unique_docs = {doc["url"]: doc for doc in documents}
        approval_date = item.get("fechaaddef") or general.get("fechaaddef") or None
        rows[key] = {
            "id": key,
            "municipio": MUNICIPALITY,
            "codigo_ine": INE_CODE,
            "titulo": title,
            "tipo": str(item.get("figura") or general.get("figura") or "planeamiento urbanístico"),
            "fecha_aprob": approval_date,
            "fecha_publicacion": item.get("fechadog") or general.get("fechadog") or None,
            "fecha_bop": item.get("fechabop") or general.get("fechabop") or None,
            "fecha_normativa_bop": item.get("fechanormativabop") or general.get("fechanormativabop") or None,
            "url": INVENTORY_URL,
            "documentos": list(unique_docs.values()),
            "source": SOURCE_NAME,
            "origen": "inventario_municipal_planeamiento",
            "incidencias_juridicas": item.get("incidencias_iuris"),
            "publication_ready": False,
            "geometry_status": "SIOTUGA publica a documentación do PXOM, sen xeometría de expediente verificada.",
        }
    return list(rows.values())


class CualedroAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the municipality's complete current planning inventory from SIOTUGA."""

    def _planning_records(self) -> list[dict[str, Any]]:
        session = requests.Session()
        response = session.get(
            INVENTORY_URL,
            timeout=30,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-cualedro/1.0")},
        )
        response.raise_for_status()
        if "siotuga.xunta.gal" not in response.url:
            raise ValueError("Unexpected SIOTUGA redirect")
        soup = BeautifulSoup(response.text, "html.parser")
        token = soup.select_one("#token")
        if token is None or not token.get("value"):
            raise ValueError("SIOTUGA inventory token is missing")
        token_value = token["value"]
        records: dict[str, dict[str, Any]] = {}
        for planning_class in PLANNING_CLASSES:
            result = session.post(
                urljoin(SIOTUGA_ROOT, "assets/inventario/query_document.php"),
                data={"id": INE_CODE, "token": token_value, "idclase": str(planning_class)},
                headers={"X-Requested-With": "XMLHttpRequest", "Referer": INVENTORY_URL},
                timeout=30,
            )
            result.raise_for_status()
            try:
                payload = result.json()
            except ValueError as exc:
                raise ValueError(f"SIOTUGA planning query {planning_class} did not return JSON") from exc
            if payload is None:
                continue
            if not isinstance(payload, list):
                raise ValueError(f"SIOTUGA planning query {planning_class} has unexpected data")
            for item in payload:
                records[str(item.get("id"))] = item

        details: dict[str, dict[str, Any]] = {}
        for document_id in records:
            result = session.post(
                urljoin(SIOTUGA_ROOT, "assets/inventario/getIOTPU.php"),
                data={"iddoc": document_id, "idp": "0", "lang": "gl_ES", "token": token_value},
                headers={"X-Requested-With": "XMLHttpRequest", "Referer": INVENTORY_URL},
                timeout=30,
            )
            result.raise_for_status()
            detail = result.json()
            if not isinstance(detail, dict) or str((detail.get("datos_xerais") or {}).get("id")) != document_id:
                raise ValueError(f"SIOTUGA detail for {document_id} was missing or mismatched")
            details[document_id] = detail
        return parse_plan_rows(list(records.values()), details)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        temporary.replace(path)
        return {"status": "ok", "rows": len(rows), "source": INVENTORY_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning_records()
        if not rows:
            raise ValueError("SIOTUGA returned no planning records for Cualedro")
        return self._write(out_jsonl, rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
