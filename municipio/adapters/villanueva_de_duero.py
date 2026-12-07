"""Official planning inventory for Villanueva de Duero (SiuCyL, Junta de CyL)."""
from __future__ import annotations

import csv
import json
from datetime import datetime
from io import StringIO
from pathlib import Path
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_CSV = (
    "https://www.jcyl.es/jcyl/cit/planeamiento_SiuCyL.csv"
)
PLANNING_DATASET = (
    "https://datosabiertos.jcyl.es/web/jcyl/risp/es/urbanismo-infraestructuras/"
    "planeamiento-urbanistico/1284870929128.csv"
)
MUNICIPALITY_CODE = "47218"
MUNICIPALITY = "Villanueva de Duero"
PLAU_URL = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
    "?bInfoPublica=N&provincia=47&municipio=218"
)
MAP_URL = "https://idecyl.jcyl.es/siur/index.html?id=47218"
USER_AGENT = "homes-municipio-villanueva-de-duero/1.0"


def _iso_date(value: str) -> str | None:
    value = (value or "").strip()
    if not value:
        return None
    for pattern in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, pattern).date().isoformat()
        except ValueError:
            pass
    return None


def parse_planning_csv(content: str) -> list[dict]:
    """Return the municipality's row from the official SiuCyL CSV."""
    rows = csv.DictReader(StringIO(content), delimiter=";")
    result = []
    for source in rows:
        code = (source.get("Código\nmun.") or source.get("Código mun.") or "").strip()
        if code != MUNICIPALITY_CODE:
            continue
        name = (source.get("Municipio") or "").strip()
        if name.casefold() != MUNICIPALITY.casefold():
            raise ValueError(f"Unexpected municipality for code {code}: {name!r}")
        plan_type = (source.get("Tipo de \nplaneam.") or source.get("Tipo de planeam.") or "").strip()
        plan_year = (source.get("Año aprobación Plan") or "").strip()
        map_url = (source.get("Enlace_ mapa") or "").strip()
        plau_url = (source.get("Enlace_PLAU") or "").strip()
        if not plan_type or not map_url.startswith("https://") or not plau_url.startswith("http"):
            raise ValueError("SiuCyL row lacks the plan type or official municipal links")
        return [{
            "id": "villanueva-de-duero-plan-general-47218",
            "municipio": MUNICIPALITY,
            "codigo_ine": MUNICIPALITY_CODE,
            "titulo": "Normas Urbanísticas Municipales de Villanueva de Duero",
            "tipo": plan_type,
            "anio_aprobacion": plan_year or None,
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_actualizacion_mapa": _iso_date(source.get("Fecha actualización\nmapa SIUCyL", "")),
            "url": PLANNING_CSV,
            "inventory_url": PLANNING_DATASET,
            "url_documentos": plau_url,
            "url_mapa": map_url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_siucyl",
            "publication_ready": False,
            "geometry": None,
            "geometry_status": "El inventario enlaza el mapa oficial; no se verificó geometría de expediente.",
        }]
    raise ValueError(f"SiuCyL CSV has no row for INE code {MUNICIPALITY_CODE}")


def _write_jsonl(path: Path, rows: list[dict]) -> dict:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    return {"status": "ok", "rows": len(rows), "source": PLANNING_CSV, "publication_ready": False}


class VillanuevaDeDueroAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        request = Request(PLANNING_CSV, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=30) as response:
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("SiuCyL planning CSV exceeds the bounded response size")
            encoding = response.headers.get_content_charset() or "latin-1"
        rows = parse_planning_csv(raw.decode(encoding, errors="replace"))
        return _write_jsonl(Path(out_jsonl), rows)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
