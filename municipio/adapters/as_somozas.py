"""As Somozas municipal planning inventory and official SIOTUGA reader."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter


SIOTUGA = "https://siotuga.xunta.gal/siotuga/"
INVENTORY_URL = SIOTUGA + "inventario.php"
MUNICIPAL_CODE = "15081"


def parse_plan_inventory(rows: list[dict[str, Any]], details: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Normalize SIOTUGA's official general planning records without inferred metadata."""
    details = details or {}
    records = []
    for source in rows:
        doc_id = str(source.get("id") or "").strip()
        if not doc_id:
            continue
        title = str(source.get("docnome") or source.get("figura") or "").strip()
        if not title:
            continue
        dates = {
            key: str(source.get(src) or "").strip() or None
            for key, src in (("fecha_aprobacion", "fechaaddef"), ("fecha_bop", "fechabop"), ("fecha_dog", "fechadog"))
        }
        docs = []
        general = details.get("datos_xerais") or {}
        root = str(general.get("filesroot") or "").strip()
        folder = str(general.get("folder") or "").strip()
        for section in details.get("elementos") or []:
            for component in section.get("componentes") or []:
                filename = str(component.get("pathesperado") or "").strip()
                if not filename or not root or not folder:
                    continue
                docs.append({
                    "titulo": str(component.get("descripcion") or filename).strip(),
                    "url": urljoin("https://descargas.xunta.es/", f"{root}{folder}/documents/{filename}"),
                })
        record = {
            "id": f"as-somozas-siotu-{doc_id}",
            "municipio": "As Somozas",
            "codigo_ine": MUNICIPAL_CODE,
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fecha": dates["fecha_aprobacion"],
            "fecha_aprobacion": dates["fecha_aprobacion"],
            "fecha_publicacion": dates["fecha_bop"],
            "url": INVENTORY_URL + "?inv=1&idconcello=15081",
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_siotu",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        record.update({key: value for key, value in dates.items() if value})
        if docs:
            record["documentos"] = docs
        records.append(record)
    return records


class AsSomozasAyuntamientoAdapter(AyuntamientoAdapter):
    """Read the municipality's adopted general plan from Xunta's SIOTUGA API."""

    def _inventory(self) -> list[dict[str, Any]]:
        session = requests.Session()
        response = session.get(INVENTORY_URL, timeout=30, headers={"User-Agent": "homes-municipio/1.0"})
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser")
        token = soup.select_one("#token")
        if token is None or not token.get("value"):
            raise ValueError("SIOTUGA response has no inventory token")
        token_value = token["value"]

        def post(path: str, data: dict[str, str]) -> Any:
            result = session.post(urljoin(SIOTUGA, path), data={**data, "token": token_value}, timeout=30)
            result.raise_for_status()
            return result.json()

        raw_rows = post("assets/inventario/query_document.php", {"id": MUNICIPAL_CODE, "idclase": "14"})
        if not isinstance(raw_rows, list):
            raise ValueError("SIOTUGA did not return a planning inventory list")
        rows = [row for row in raw_rows if isinstance(row, dict)]
        if not rows:
            raise ValueError("SIOTUGA returned no general planning documents for As Somozas")
        detail_records = []
        for row in rows:
            doc_id = str(row.get("id") or "").strip()
            if not doc_id:
                continue
            detail = post("assets/inventario/getIOTPU.php", {
                "iddoc": doc_id,
                "idp": "0",
                "lang": "gl_ES",
            })
            detail_records.append((row, detail if isinstance(detail, dict) else {}))
        return [record for row, details in detail_records for record in parse_plan_inventory([row], details)]

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "count": len(rows), "written": len(rows), "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._inventory())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
