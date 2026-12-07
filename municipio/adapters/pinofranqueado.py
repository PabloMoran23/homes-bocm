"""Pinofranqueado official notice board and current planning record."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

SITEX_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37425"


def _iso_date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_planning_record(page: str) -> dict[str, Any]:
    """Parse SITEX's individual PGM record; reject changed/wrong records."""
    soup = BeautifulSoup(page, "html.parser")
    text = " ".join(soup.stripped_strings)
    if "Plan General Municipal" not in text or "Pinofranqueado" not in text:
        raise ValueError("SITEX response is not the Pinofranqueado Plan General Municipal record")
    fields: dict[str, str] = {}
    for row in soup.select("tr"):
        heading = row.find("th")
        value = row.find("td")
        if heading and value:
            fields[" ".join(heading.stripped_strings)] = " ".join(value.stripped_strings)
    if fields.get("Estado") != "Vigente":
        raise ValueError("SITEX does not mark the Pinofranqueado PGM as vigente")
    approval = _iso_date(fields.get("Fecha AD"))
    publication = _iso_date(fields.get("Fecha de publicación AD"))
    if not approval or not publication:
        raise ValueError("SITEX PGM record lacks explicit approval/publication dates")
    identity = "sitex:37425"
    return {
        "id": "pinofranqueado-plan-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
        "municipio": "Pinofranqueado",
        "codigo_ine": "10146",
        "titulo": "Plan General Municipal de Pinofranqueado",
        "tipo": "planeamiento_urbanistico",
        "fase": "vigente",
        "fecha": approval,
        "fecha_aprob": approval,
        "fecha_publicacion": publication,
        "url": SITEX_URL,
        "source": "registro_autonomico_planeamiento",
        "origen": "SITEX",
        "estado": fields["Estado"],
        "expediente": fields.get("Nº de depósito"),
        "referencia": fields.get("Referencia"),
        "diario_publicacion": fields.get("Diario de publicación AD"),
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "SITEX ficha verificada; geometría municipal no extraída",
    }


class PinofranqueadoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://pinofranqueado.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Gestiona's shared reader keeps the Wicket session and follows every
        # "Mostrar más" page without topic or date filters.
        return read_board(board_url)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(SITEX_URL, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-pinofranqueado/1.0")})
        with urlopen(request, timeout=30) as response:
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("SITEX response exceeds 2 MB")
            page = body.decode(response.headers.get_content_charset() or "utf-8")
        row = parse_planning_record(page)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {"status": "ok", "rows": 1, "source": SITEX_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
