"""Municipal notice board and RPUC planning inventory for Sant Martí de Centelles."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

RPUC_BASE = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica"
RPUC_PAGE = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?reqCode=cerca&municipiSel=08224"
MUNICIPALITY = "Sant Martí de Centelles"
INE_CODE = "08224"


def parse_planning_payload(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize one RPUC page, retaining only this municipality's own records."""
    result: dict[str, dict[str, Any]] = {}
    for record in payload.get("llistat", []):
        if record.get("municipi") != MUNICIPALITY:
            continue
        code = str(record.get("codi") or "").strip()
        title = str(record.get("tema") or "").strip()
        if not code or not title:
            continue
        key = f"sant-marti-centelles-rpuc-{code}"
        publication = _iso_datetime(record.get("dataPublicacio"))
        approval = _iso_datetime(record.get("dataAprovacio"))
        result[key] = {
            "id": key,
            "municipio": MUNICIPALITY,
            "codigo_ine": INE_CODE,
            "titulo": title,
            "tipo": str(record.get("instrumentca") or "planeamiento urbanístico"),
            "url": RPUC_PAGE,
            "url_documento": f"https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/detallExpedient/{code}",
            "source": "ayuntamiento",
            "origen": "RPUC",
            "rpuc_id": code,
            "fecha": _iso_datetime(record.get("data")),
            "fecha_publicacion": publication,
            "fecha_aprob": approval,
            "publication_ready": False,
            "geometry_status": "No se obtuvo geometría de parcela del registro",
        }
    return list(result.values())


def _iso_datetime(value: Any) -> str | None:
    if not value:
        return None
    match = re.match(r"^(\d{4})-(\d{2})-(\d{2})", str(value))
    if not match:
        return None
    return "-".join(match.groups())


class SantMartiDeCentellesAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://santmartidecentelles.eadministracio.cat")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # This eAdministracio seat uses the same public Wicket board protocol as Gestiona.
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))

    def _planning_records(self) -> list[dict[str, Any]]:
        session = requests.Session()
        headers = {"User-Agent": self.config.get("user_agent", "homes-municipio-sant-marti-de-centelles/1.0")}
        rows: dict[str, dict[str, Any]] = {}
        first_record = 0
        page_size = 100
        total: int | None = None
        seen_pages: set[tuple[int, tuple[str, ...]]] = set()
        while total is None or first_record < total:
            response = session.get(
                RPUC_BASE,
                params={"municipi": INE_CODE, "idioma": "ca", "firstRecord": first_record,
                        "rpp": page_size, "sortDirection": "asc"},
                headers={**headers, "Referer": RPUC_PAGE},
                timeout=30,
            )
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get("llistat"), list):
                raise ValueError("RPUC response has no llistat array")
            total = int(payload.get("totals") or 0)
            page_rows = parse_planning_payload(payload)
            page_key = (first_record, tuple(row["id"] for row in page_rows))
            if page_key in seen_pages:
                raise ValueError("RPUC pagination repeated a page")
            seen_pages.add(page_key)
            for row in page_rows:
                rows.setdefault(row["id"], row)
            returned = len(payload["llistat"])
            if returned == 0:
                break
            first_record += returned
            if first_record >= total:
                break
        return list(rows.values())

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": RPUC_PAGE, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, []) | {"status": "disabled", "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
