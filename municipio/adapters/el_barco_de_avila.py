"""Municipal planning index and shared Gestiona notice-board integration."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import read_board

PLANNING_INDEX = "https://aytobarcodeavila.net/index.php?Itemid=12&id=6&option=com_content&view=article"
USER_AGENT = "homes-municipio-el-barco-de-avila/1.0"

# These are the instrument-level documents explicitly linked from the official
# municipal planning index. Dates and geometry are intentionally left absent.
PLANNING_ITEMS = (
    ("Normas Urbanísticas Municipales de El Barco de Ávila", "Normas Urbanísticas Municipales", "https://www.aytobarcodeavila.com/ficheros/1NORMATIVA-20121126-123137.pdf", "Planeamiento general vigente; el índice municipal lo identifica como documento normativo."),
    ("Modificación puntual nº 11 de las Normas Urbanísticas Municipales", "Modificación puntual de planeamiento", "https://aytobarcodeavila.net/normativa/MP11.NUM2023/001.MP11.MEMORIA/001.MP11.DOC-DILIGENCIADO%20PARA%20APROBACI%C3%93N%20DEFINITIVA.pdf", "Adaptación del planeamiento por la categoría de conjunto histórico; el índice la identifica como diligenciada para aprobación definitiva."),
    ("Plan Especial de Protección del Conjunto Histórico de la Villa de El Barco de Ávila (PEPCH2023)", "Plan Especial", "https://aytobarcodeavila.net/normativa/PEPCH2023/001.DN-NU.NORMATIVA/PEPCH.DN-NU-NORMATIVA.pdf", "Documento normativo del plan especial enlazado desde el índice municipal."),
    ('Estudio de Detalle «Hotel Mirador de Gredos»', "Estudio de detalle", "https://aytobarcodeavila.net/images/stories/noticias/2025/AGOSTO%202025/20250729_WEB-ED%20MIRADOR%20DE%20GREDOS%2005%202025%20EAD_cf-3.pdf", "Estudio de detalle en suelo urbano consolidado enlazado desde el índice municipal."),
)


def parse_planning_index(page: str) -> list[dict[str, Any]]:
    """Return the instrument records only while the official index is recognizable."""
    required = ("DOCUMENTO NORMATIVO", "MP11.NUM2023", "PEPCH2023", "ESTUDIO DE DETALLE")
    normalized = page.upper()
    if not all(token in normalized for token in required):
        raise ValueError("El índice municipal de planeamiento ha cambiado o está incompleto")
    rows = []
    for title, kind, document_url, description in PLANNING_ITEMS:
        stable = hashlib.sha256(document_url.encode("utf-8")).hexdigest()[:16]
        rows.append({
            "id": f"el-barco-de-avila-proyecto-{stable}",
            "municipio": "El Barco de Ávila",
            "codigo_ine": "05021",
            "titulo": title,
            "tipo": kind,
            "fase": None,
            "fecha": None,
            "fecha_publicacion": None,
            "fecha_acuerdo": None,
            "fecha_aprob": None,
            "url": PLANNING_INDEX,
            "url_documento": document_url,
            "source": "ayuntamiento",
            "origen": "planeamiento_municipal",
            "descripcion": description,
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El índice y los documentos consultados no proporcionan geometría de proyecto verificable.",
        })
    return rows


class ElBarcoDeAvilaAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://aytobarcodeavila.net")

    def read_anuncios(self, board_url: str):
        return read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(PLANNING_INDEX, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("El índice municipal supera el tamaño máximo de lectura")
            charset = response.headers.get_content_charset() or "utf-8"
        rows = parse_planning_index(body.decode(charset, "replace"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_INDEX, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público de licencias concedidas."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
