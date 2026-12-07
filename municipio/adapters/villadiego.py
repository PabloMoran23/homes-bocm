"""Villadiego's current municipal planning record from the Junta de Castilla y León."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_CSV = (
    "https://datosabiertos.jcyl.es/web/jcyl/risp/es/urbanismo-infraestructuras/"
    "planeamiento-urbanistico/1284870929128.csv"
)
PLANNING_ARCHIVE = (
    "https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do"
    "?bInfoPublica=N&provincia=09&municipio=427"
)
MAP_URL = "https://idecyl.jcyl.es/siur/index.html?id=09427"


def parse_planning_csv(content: bytes) -> list[dict[str, Any]]:
    """Return the municipality's authoritative general-plan inventory row."""
    text = content.decode("cp1252-sig" if content.startswith(b"\xef\xbb\xbf") else "cp1252")
    reader = csv.DictReader(io.StringIO(text), delimiter=";")
    rows = [row for row in reader if row.get("Código\nmun.", "").strip() == "09427"]
    if len(rows) != 1:
        raise ValueError(f"Expected one Villadiego planning row, found {len(rows)}")
    row = rows[0]
    plan_type = row.get("Tipo de \nplaneam.", "").strip()
    if plan_type != "NUM":
        raise ValueError(f"Unexpected Villadiego plan type: {plan_type!r}")
    year = row.get("Año aprobación Plan", "").strip()
    if not year.isdigit() or not row.get("Enlace_ mapa", "").strip():
        raise ValueError("Villadiego planning row lacks its approval year or official map")
    identity = f"09427|{plan_type}|{year}|{row['Enlace_ mapa'].strip()}"
    return [{
        "id": "villadiego-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
        "municipio": "Villadiego",
        "codigo_ine": "09427",
        "titulo": "Normas Urbanísticas Municipales de Villadiego",
        "tipo": "NUM",
        "fase": "planeamiento vigente según inventario SiuCyL",
        "fecha": None,
        "fecha_publicacion": None,
        "fecha_aprob": None,
        "anio_aprobacion": year,
        "url": PLANNING_CSV,
        "url_documento": PLANNING_ARCHIVE,
        "url_mapa": row["Enlace_ mapa"].strip(),
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_junta_castilla_y_leon",
        "descripcion": (
            "El inventario oficial de planeamiento de Castilla y León registra "
            f"NUM, con año de aprobación {year}. El archivo PLAU enlazado ofrece "
            "los instrumentos urbanísticos asociados al municipio."
        ),
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "El inventario no aporta geometría de actuaciones municipales",
    }]


class VilladiegoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://villadiego.sedelectronica.es")

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_CSV}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_CSV, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-villadiego/1.0")})
        with urlopen(request, timeout=30) as response:
            content = response.read(2_000_001)
        if len(content) > 2_000_000:
            raise ValueError("Official planning CSV exceeds bounded response size")
        return self._write(out_jsonl, parse_planning_csv(content))

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path) -> dict[str, Any]:
        return VilladiegoAyuntamientoAdapter._write(Path(out_jsonl), [])

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._empty(out_jsonl)
