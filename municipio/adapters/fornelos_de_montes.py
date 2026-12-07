"""Official SIOTUGA planning inventory for Fornelos de Montes."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests

from municipio.adapters.portal import AyuntamientoAdapter

SIOTUGA = "https://siotuga.xunta.gal/siotuga/"
INVENTORY_URL = SIOTUGA + "inventario?lang=es_ES&codine=36019"
_DATE_FIELDS = {
    "fecha_aprob": "fechaaddef",
    "fecha_bop": "fechabop",
    "fecha_dog": "fechadog",
    "fecha_normativa_bop": "fechanormativabop",
}
_CLASSES = ((14, "planeamiento_general"), (13, "planeamiento_desarrollo"), (16, "planeamiento_historico"))


def _iso(value: Any) -> str | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        return None


def parse_planning_records(payload: str, *, kind: str = "planeamiento_general") -> list[dict[str, Any]]:
    """Convert SIOTUGA's documented inventory response to project records."""
    raw = json.loads(payload)
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError("SIOTUGA inventory response is not a list")
    records: dict[str, dict[str, Any]] = {}
    for item in raw:
        if not isinstance(item, dict) or not item.get("id"):
            raise ValueError("SIOTUGA inventory row has no document id")
        doc_id = str(item["id"])
        title = str(item.get("docnome") or item.get("figura") or "Planeamiento urbanístico").strip()
        identity = f"36019|{doc_id}"
        record_id = "fornelos-siotuga-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        dates = {key: _iso(item.get(source_key)) for key, source_key in _DATE_FIELDS.items()}
        records[record_id] = {
            "id": record_id,
            "municipio": "Fornelos de Montes",
            "codigo_ine": "36019",
            "titulo": title,
            "tipo": str(item.get("figura") or kind),
            "fase": kind,
            "fecha": dates["fecha_aprob"],
            **dates,
            "url": INVENTORY_URL,
            "source": "xunta_siotuga",
            "origen": kind,
            "siotuga_document_id": doc_id,
            "siotuga_figura_id": item.get("idfigura"),
            "incidencias_juridicas": item.get("incidencias_iuris"),
            "publication_ready": False,
            "geometry_status": "SIOTUGA inventory record; no project geometry supplied by this endpoint",
        }
    return list(records.values())


def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    return {"status": "ok", "rows": len(rows), "source": INVENTORY_URL, "publication_ready": False}


class FornelosDeMontesAdapter(AyuntamientoAdapter):
    """Read the Xunta's municipality inventory, including historic plan sections."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://fornelos.gal")

    def fetch_projects(self) -> list[dict[str, Any]]:
        session = requests.Session()
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-fornelos-de-montes/1.0")}
        page = session.get(INVENTORY_URL, timeout=30, headers=headers)
        page.raise_for_status()
        if page.url.split("?")[0] != (SIOTUGA + "inventario"):
            raise ValueError("Unexpected SIOTUGA inventory redirect")
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(page.content, "html.parser")
        token = soup.select_one("#token")
        if token is None or not token.get("value"):
            raise ValueError("SIOTUGA inventory page has no query token")
        rows: dict[str, dict[str, Any]] = {}
        for class_id, kind in _CLASSES:
            response = session.post(
                urljoin(SIOTUGA, "assets/inventario/query_document.php"),
                data={"id": "36019", "token": token["value"], "idclase": str(class_id)},
                timeout=30,
                headers=headers,
            )
            response.raise_for_status()
            for record in parse_planning_records(response.text, kind=kind):
                rows.setdefault(record["id"], record)
        if not rows:
            raise ValueError("SIOTUGA returned no Fornelos planning inventory records")
        return list(rows.values())

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return _write(out_jsonl, self.fetch_projects())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return _write(out_jsonl, []) | {"disabled": True, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
