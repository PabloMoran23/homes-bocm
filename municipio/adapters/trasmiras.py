"""Trasmiras: SIOTUGA planning inventory; notices use the shared Gestiona reader."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

SIOTUGA_BASE = "https://siotuga.xunta.gal/siotuga/"
SIOTUGA_INVENTORY = urljoin(SIOTUGA_BASE, "inventario.php?inv=1&idconcello=32082")
PLANNING_CLASSES = (14, 13, 16, 18)
USER_AGENT = "homes-municipio-trasmiras/1.0"


def parse_planning_inventory(payloads: dict[int, list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """Normalize SIOTUGA's four official planning inventories without date inference."""
    records: dict[str, dict[str, Any]] = {}
    for instrument_class in PLANNING_CLASSES:
        for item in payloads.get(instrument_class, []):
            document_id = str(item.get("id") or "").strip()
            if not document_id:
                continue
            key = f"siotuga-32082-{document_id}"
            records[key] = {
                "id": key,
                "municipio": "Trasmiras",
                "codigo_ine": "32082",
                "titulo": str(item.get("docnome") or item.get("figura") or "").strip(),
                "tipo": str(item.get("figura") or "").strip(),
                "fecha_aprobacion": item.get("fechaaddef") or None,
                "fecha_publicacion": item.get("fechadog") or None,
                "fecha_bop": item.get("fechabop") or None,
                "url": SIOTUGA_INVENTORY,
                "inventory_url": SIOTUGA_INVENTORY,
                "source": "xunta_siotuga",
                "origen": "inventario_planeamiento",
                "documento_id": document_id,
                "clase_inventario": instrument_class,
                "publication_ready": False,
                "geometry_status": "unavailable",
            }
    return list(records.values())


def fetch_planning_inventory() -> list[dict[str, Any]]:
    """Read the public SIOTUGA inventory endpoints for all exposed plan types."""
    session = requests.Session()
    page = session.get(SIOTUGA_INVENTORY, timeout=40, headers={"User-Agent": USER_AGENT})
    page.raise_for_status()
    token_node = BeautifulSoup(page.content, "html.parser").select_one("#token")
    if token_node is None or not token_node.get("value"):
        raise ValueError("SIOTUGA inventory page did not expose its public request token")
    token = str(token_node["value"])
    payloads: dict[int, list[dict[str, Any]]] = {}
    endpoint = urljoin(SIOTUGA_BASE, "assets/inventario/query_document.php")
    for instrument_class in PLANNING_CLASSES:
        response = session.post(
            endpoint,
            data={"id": "32082", "token": token, "idclase": str(instrument_class)},
            timeout=40,
            headers={"User-Agent": USER_AGENT, "Referer": SIOTUGA_INVENTORY},
        )
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, list):
            raise ValueError(f"SIOTUGA class {instrument_class} returned a non-list response")
        payloads[instrument_class] = result
    return parse_planning_inventory(payloads)


class TrasmirasAyuntamientoAdapter(AyuntamientoAdapter):
    """Planning feed adapter; public notices are read by municipio.gestiona_board."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = fetch_planning_inventory()
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )
        return {
            "count": len(rows),
            "written": len(rows),
            "publication_ready": False,
            "coverage": "siotuga_municipal_planning_inventory",
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _disabled(out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._disabled(out_jsonl)
