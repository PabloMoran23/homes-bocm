"""Vilar de Barrio: public municipal planning records from Xunta SIOTUGA.

The municipal notice board uses the shared Gestiona reader configured in the
manifest. This adapter captures SIOTUGA's official municipal planning inventory.
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
import urllib.request
import http.cookiejar
from pathlib import Path
from typing import Any

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://siotuga.xunta.gal/siotuga/inventario?inv=1&idconcello=32089"
SIOTUGA_ROOT = "https://siotuga.xunta.gal/siotuga/"
PLANNING_CLASSES = ((14, "planeamiento_general"), (13, "planeamiento_desarrollo"),
                    (16, "planeamiento_historico"), (18, "delimitacion_nucleos"))
USER_AGENT = "homes-municipio-vilar-de-barrio/1.0"


def parse_planning_rows(payloads: dict[int, Any]) -> list[dict[str, Any]]:
    """Normalize SIOTUGA's class lists, retaining official types and dates."""
    rows: dict[str, dict[str, Any]] = {}
    for class_id, category in PLANNING_CLASSES:
        records = payloads.get(class_id) or []
        if not isinstance(records, list):
            raise ValueError(f"SIOTUGA class {class_id} response is not a list")
        for item in records:
            if not isinstance(item, dict) or not item.get("id"):
                raise ValueError(f"SIOTUGA class {class_id} contains an invalid record")
            document_id = str(item["id"])
            identifier = "vilar-de-barrio-siotuga-" + hashlib.sha256(document_id.encode()).hexdigest()[:20]
            row = {
                "id": identifier,
                "municipio": "Vilar de Barrio",
                "codigo_ine": "32089",
                "titulo": str(item.get("docnome") or item.get("figura") or "Planeamento municipal"),
                "tipo": str(item.get("figura") or category),
                "fase": str(item.get("estado") or ""),
                "url": PLANNING_URL,
                "url_documento": PLANNING_URL,
                "source": "xunta_siotuga",
                "origen": category,
                "siotuga_id": document_id,
                "fecha_aprob": _iso_date(item.get("fechaaddef")),
                "fecha_publicacion": _iso_date(item.get("fechabop") or item.get("fechadog")),
                "fecha_publicacion_bop": _iso_date(item.get("fechabop")),
                "fecha_publicacion_dog": _iso_date(item.get("fechadog")),
                "fecha_normativa_bop": _iso_date(item.get("fechanormativabop")),
                "fecha": None,
                "descripcion": str(item.get("incidencias_iuris") or ""),
                "lat": None,
                "lon": None,
                "geometry": None,
                "publication_ready": False,
                "geometry_status": "SIOTUGA inventory row; no geometry captured",
            }
            rows[identifier] = row
    return list(rows.values())


def _iso_date(value: Any) -> str | None:
    if not value:
        return None
    value = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return value
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
    if match:
        day, month, year = map(int, match.groups())
        try:
            from datetime import date
            return date(year, month, day).isoformat()
        except ValueError:
            return None
    return None


def _request(opener: urllib.request.OpenerDirector, url: str, data: dict[str, str] | None = None) -> bytes:
    encoded = urllib.parse.urlencode(data).encode() if data is not None else None
    request = urllib.request.Request(url, data=encoded, headers={"User-Agent": USER_AGENT})
    with opener.open(request, timeout=35) as response:
        body = response.read(4_000_001)
        if len(body) > 4_000_000:
            raise ValueError("SIOTUGA response exceeds 4 MB")
        return body


def read_planning() -> list[dict[str, Any]]:
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    page = _request(opener, PLANNING_URL).decode("utf-8", errors="replace")
    token_match = re.search(r"id=['\"]token['\"]\s+name=['\"]token['\"]\s+value=['\"]([^'\"]+)", page)
    if not token_match:
        raise ValueError("SIOTUGA inventory no longer exposes its public query token")
    token = token_match.group(1)
    payloads: dict[int, Any] = {}
    for class_id, _ in PLANNING_CLASSES:
        raw = _request(opener, SIOTUGA_ROOT + "assets/inventario/query_document.php", {
            "id": "32089", "token": token, "idclase": str(class_id),
        }).decode("utf-8", errors="replace")
        try:
            payloads[class_id] = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"SIOTUGA class {class_id} returned invalid JSON") from exc
    return parse_planning_rows(payloads)


class VilarDeBarrioAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = read_planning()
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
