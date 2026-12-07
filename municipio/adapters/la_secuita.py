"""Official planning register reader for La Secuita."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

RPUC_SEARCH = "https://planejamenturbanisme.territori.gencat.cat/rpucportal/consulta/llistat"
RPUC_API = "https://planejamenturbanisme.territori.gencat.cat/RPUC-portal/rest/consulta/basica"
INE_CODE = "43144"


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip().split(" ", 1)[0]
    if len(value) == 10 and value[4:5] == "-" and value[7:8] == "-":
        return value
    return None


def parse_projects(payload: dict) -> list[dict]:
    """Normalize RPUC's planning inventory without adding inferred dates."""
    records = payload.get("llistat")
    if not isinstance(records, list):
        raise ValueError("RPUC response has no llistat")
    result = []
    for item in records:
        code = str(item.get("codi") or "").strip()
        title = str(item.get("tema") or "").strip()
        if not code or not title:
            continue
        result.append({
            "id": "la-secuita-rpuc-" + hashlib.sha256(code.encode()).hexdigest()[:20],
            "municipio": "La Secuita",
            "codigo_ine": INE_CODE,
            "titulo": title,
            "tipo": item.get("instrumentca"),
            "fase": item.get("vigencia"),
            "fecha": _iso(item.get("data")),
            "fecha_publicacion": _iso(item.get("dataPublicacio")),
            "fecha_aprob": _iso(item.get("dataAprovacio")),
            "expediente": item.get("nomComplet"),
            "url": RPUC_SEARCH,
            "url_documento": f"https://planejamenturbanisme.territori.gencat.cat/rpucportal/consulta/detallExpedient/{code}",
            "source": "ayuntamiento",
            "origen": "registre_planejament_urbanistic_catalunya",
            "descripcion": item.get("instrumentca"),
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registro no aporta geometría del expediente en el resultado consultado",
        })
    return result


class LaSecuitaAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the official RPUC planning inventory; notices use Gestiona shared reader."""

    def __init__(self, slug, config=None, base_url=""):
        super().__init__(slug, config, base_url or "https://lasecuita.cat")

    def _planning_records(self) -> list[dict]:
        first = 0
        rows: dict[str, dict] = {}
        total = None
        while total is None or first < total:
            query = urlencode({
                "municipi": INE_CODE,
                "idioma": "ca",
                "firstRecord": first,
                "rpp": 100,
                "sortDirection": "desc",
            })
            request = Request(
                f"{RPUC_API}?{query}",
                headers={"Accept": "application/json", "User-Agent": self.config.get("user_agent", "homes-municipio-la-secuita/1.0")},
            )
            with urlopen(request, timeout=30) as response:
                payload = json.loads(response.read(4_000_001).decode("utf-8"))
            if not isinstance(payload, dict) or not isinstance(payload.get("llistat"), list):
                raise ValueError("RPUC returned an unexpected response")
            total = int(payload.get("totals", 0))
            page = parse_projects(payload)
            for record in page:
                rows.setdefault(record["id"], record)
            if not payload["llistat"]:
                break
            first += len(payload["llistat"])
        if total is None or len(rows) == 0:
            raise ValueError("RPUC did not expose planning records for La Secuita")
        return list(rows.values())

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": RPUC_SEARCH, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, self._planning_records())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
