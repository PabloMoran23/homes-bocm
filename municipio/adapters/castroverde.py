"""Adapter for the official Castroverde Gestiona notice board."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_CLASSES = {"14": "planeamiento_general", "13": "planeamiento_desarrollo",
                    "16": "planeamiento_historico", "18": "delimitacion_nucleos_rurales"}


def parse_planning_records(payload: str, *, ine_code: str = "27011", inventory_url: str = "http://siotuga.xunta.gal/siotuga/inventario.php") -> list[dict[str, Any]]:
    """Convert one SIOTUGA municipal document-class response to project rows."""
    data = json.loads(payload)
    if data is None:
        return []
    if not isinstance(data, list):
        raise ValueError("Unexpected SIOTUGA response")
    rows = []
    for item in data:
        record_id = str(item.get("id") or "").strip()
        title = str(item.get("docnome") or item.get("figura") or "").strip()
        if not record_id or not title:
            raise ValueError("SIOTUGA record missing ID or title")
        figure = str(item.get("figura") or "").strip()
        identity = f"siotuga-{ine_code}-{record_id}"
        rows.append({
            "id": identity,
            "municipio": "Castroverde",
            "codigo_ine": ine_code,
            "titulo": title,
            "tipo": figure or "instrumento urbanístico",
            "fecha_aprob": item.get("fechaaddef"),
            "fecha_bop": item.get("fechabop"),
            "fecha_dog": item.get("fechadog"),
            "fecha_normativa_bop": item.get("fechanormativabop"),
            "incidencias_juridicas": item.get("incidencias_iuris"),
            "url": inventory_url,
            "source": "xunta_galicia_siotuga",
            "origen": "inventario_municipal_planeamiento",
            "siotuga_id": record_id,
            "publication_ready": False,
            "geometry_status": "SIOTUGA listing does not expose project geometry",
        })
    return rows


class CastroverdeAyuntamientoAdapter(AyuntamientoAdapter):
    """Use the shared Gestiona reader so pagination and stable IDs stay aligned."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(
            board_url,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
            insecure_ssl=self.config.get("insecure_ssl") is True,
        )

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        base = str(self.config.get("planning_url") or "http://siotuga.xunta.gal/siotuga/inventario.php")
        ine_code = str(self.config.get("ine_code") or "27011")
        session = requests.Session()
        response = session.get(base, timeout=30, headers={"User-Agent": "homes-municipio-castroverde/1.0"})
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser")
        token = soup.select_one("#token")
        if token is None or not token.get("value"):
            raise ValueError("SIOTUGA inventory page did not expose a query token")
        records: dict[str, dict[str, Any]] = {}
        endpoint = response.url.rsplit("/", 1)[0] + "/assets/inventario/query_document.php"
        for class_id, kind in PLANNING_CLASSES.items():
            query = session.post(endpoint, data={"id": ine_code, "token": token["value"], "idclase": class_id}, timeout=30,
                                 headers={"User-Agent": "homes-municipio-castroverde/1.0", "Referer": response.url})
            query.raise_for_status()
            for record in parse_planning_records(query.text, ine_code=ine_code, inventory_url=response.url):
                record["tipo_inventario"] = kind
                records.setdefault(record["id"], record)
        rows = list(records.values())
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": response.url, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _disabled(path: Path, reason: str) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
