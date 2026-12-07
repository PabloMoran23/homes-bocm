"""Matallana de Torío uses the shared Gestiona announcement-board reader."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PLANNING_CSV = "https://www.jcyl.es/jcyl/cit/planeamiento_SiuCyL.csv"
PLANNING_MAP = "https://idecyl.jcyl.es/siur/index.html?id=24098"
PLANNING_DOCUMENTS = "http://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=098"


def parse_planning_csv(content: str) -> dict[str, Any]:
    """Return Matallana's official current-plan registry row, without geometry."""
    reader = csv.reader(io.StringIO(content, newline=""), delimiter=";")
    rows = list(reader)
    if len(rows) < 2:
        raise ValueError("El CSV SIUCyL no contiene filas de planeamiento")
    matches = [row for row in rows[1:] if row and row[0].strip().strip('"') == "24098"]
    if len(matches) != 1 or len(matches[0]) < 8:
        raise ValueError("No se encontró una fila SIUCyL única y completa para el INE 24098")
    row = matches[0]
    municipality, plan_type, approval_year = row[2].strip(), row[3].strip(), row[4].strip()
    if municipality.casefold() != "matallana de torío" or plan_type != "NUT" or approval_year != "2024":
        raise ValueError("Cambió el registro de planeamiento de Matallana; requiere revisión")
    map_url, documents_url = row[6].strip(), row[7].strip()
    if map_url != PLANNING_MAP or documents_url != PLANNING_DOCUMENTS:
        raise ValueError("Cambió el enlace SIUCyL de Matallana; requiere revisión")
    return {
        "id": "matallana-de-torio-plan-24098",
        "municipio": "Matallana de Torío",
        "codigo_ine": "24098",
        "titulo": "Normas Urbanísticas Territoriales de la provincia de León",
        "tipo": "NUT",
        "fase": "planeamiento vigente según SIUCyL",
        "anio_aprobacion": 2024,
        "fecha": None,
        "fecha_publicacion": None,
        "fecha_aprob": None,
        "url": PLANNING_CSV,
        "url_mapa": map_url,
        "url_documentos": documents_url,
        "source": "Junta de Castilla y León",
        "origen": "inventario_planeamiento_siucyl",
        "descripcion": "Registro oficial de planeamiento vigente; el instrumento indicado es provincial y no representa un expediente municipal activo.",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría asociada a un proyecto municipal.",
    }


class MatallanaDeTorioAyuntamientoAdapter(AyuntamientoAdapter):
    """Portal adapter for the municipal electronic notice board.

    The municipal website's Tablón de Anuncios entry redirects to the official
    Gestiona board. No separate public historical archive was found.
    """

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        raise NotImplementedError("No hay un registro municipal de licencias configurado")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        raise NotImplementedError("No hay un registro municipal de licencias configurado")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_CSV, headers={"User-Agent": "homes-municipio-matallana-de-torio/1.0"})
        with urlopen(request, timeout=30) as response:
            data = response.read(2_000_001)
            if len(data) > 2_000_000:
                raise ValueError("El CSV SIUCyL supera el límite de lectura")
            content = data.decode(response.headers.get_content_charset() or "latin-1")
        row = parse_planning_csv(content)
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": PLANNING_CSV, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Read every exposed page of the official municipal Gestiona board."""
        return read_board(
            board_url,
            insecure_ssl=self.config.get("insecure_ssl") is True,
            delay_s=float(self.config.get("request_delay_s") or 0.4),
        )
