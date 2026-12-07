"""Municipal notice board and official planning inventory for Portas."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
import http.cookiejar
import urllib.request
from urllib.request import Request

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SIOTUGA_INVENTORY = "https://siotuga.xunta.gal/siotuga/inventario.php?idconcello=36040&inv=1"
SIOTUGA_QUERY = "https://siotuga.xunta.gal/siotuga/assets/inventario/query_document.php"
TOKEN_RE = re.compile(r"id=['\"]token['\"][^>]*value=['\"]([^'\"]+)['\"]", re.I)


def parse_planning_records(html: str, payload: str) -> list[dict[str, Any]]:
    """Turn SIOTUGA's explicit Portas planning results into project rows."""
    token = TOKEN_RE.search(html)
    if not token:
        raise ValueError("SIOTUGA inventory page did not expose its query token")
    try:
        records = json.loads(payload)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("SIOTUGA returned invalid planning JSON") from exc
    if records is None:
        return []
    if not isinstance(records, list):
        raise ValueError("SIOTUGA planning response is not a list")
    rows = []
    for item in records:
        if not isinstance(item, dict) or not item.get("id") or not item.get("docnome"):
            raise ValueError("SIOTUGA returned an incomplete planning record")
        approval = _iso(item.get("fechaaddef"))
        bop = _iso(item.get("fechabop"))
        dog = _iso(item.get("fechadog"))
        doc_id = str(item["id"])
        rows.append({
            "id": f"portas-siotuga-{doc_id}",
            "municipio": "Portas",
            "codigo_ine": "36040",
            "titulo": str(item["docnome"]),
            "tipo": str(item.get("figura") or "planeamiento general"),
            "fase": "aprobación definitiva" if approval else None,
            "fecha_aprob": approval,
            "fecha_publicacion": bop or dog,
            "url": SIOTUGA_INVENTORY,
            "url_documento": SIOTUGA_INVENTORY,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_siotuga",
            "siotuga_document_id": doc_id,
            "boletin_bop": bop,
            "boletin_dog": dog,
            "publication_ready": False,
            "geometry_status": "No se capturó geometría del visor SIOTUGA",
        })
    return rows


def _iso(value: Any) -> str | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:
        return None


class PortasAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads the complete Gestiona board and Portas's Xunta planning inventory."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Sede Electrónica is hosted on sedelectronica.gal, but the live page uses
        # the same Wicket/Gestiona table and AJAX pagination as the shared reader.
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))

    @staticmethod
    def _fetch(url: str, *, data: bytes | None = None, opener: urllib.request.OpenerDirector | None = None) -> str:
        request = Request(
            url,
            data=data,
            headers={
                "User-Agent": "homes-municipio-portas/1.0",
                "Accept": "text/html,application/json",
                **({"Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"} if data else {}),
            },
        )
        client = opener or urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        with client.open(request, timeout=30) as response:
            body = response.read(3_000_001)
            if len(body) > 3_000_000:
                raise ValueError("SIOTUGA response exceeded 3 MB")
            return body.decode(response.headers.get_content_charset() or "utf-8")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        html = self._fetch(SIOTUGA_INVENTORY, opener=opener)
        token_match = TOKEN_RE.search(html)
        if not token_match:
            raise ValueError("SIOTUGA inventory page did not expose its query token")
        rows_by_id: dict[str, dict[str, Any]] = {}
        for class_id in (14, 13, 16, 18):
            data = urlencode({"id": "36040", "token": token_match.group(1), "idclase": str(class_id)}).encode()
            payload = self._fetch(SIOTUGA_QUERY, data=data, opener=opener)
            for row in parse_planning_records(html, payload):
                rows_by_id.setdefault(row["id"], row)
        rows = list(rows_by_id.values())
        if not rows:
            raise ValueError("SIOTUGA returned no official planning records for Portas")
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SIOTUGA_INVENTORY, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public municipal licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
