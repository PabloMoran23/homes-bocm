"""Casar de Cáceres: Gestiona notice board and SITEX planning record."""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

BOARD_URL = "https://casardecaceres.sedelectronica.es/board/"
PLANNING_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37115"
USER_AGENT = "homes-municipio-casar-de-caceres/1.0"


def parse_planning(html: str) -> list[dict[str, Any]]:
    """Parse the single SITEX PGM record and its expressly dated milestones."""
    soup = BeautifulSoup(html, "html.parser")
    text = " ".join(soup.stripped_strings)
    if "Plan General Municipal" not in text or "Casar de Cáceres" not in text:
        raise ValueError("SITEX page does not identify the Casar de Cáceres PGM")
    if not re.search(r"Estado\s+Vigente", text, re.I):
        raise ValueError("SITEX no longer marks the Casar de Cáceres PGM as vigente")

    milestones = []
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if not any("TRÁMITES" in " ".join(r.stripped_strings).upper() for r in rows[:1]):
            continue
        for row in rows:
            cells = [" ".join(cell.stripped_strings) for cell in row.find_all(["td", "th"])]
            if len(cells) < 2 or not re.fullmatch(r"\d{2}/\d{2}/\d{4}", cells[0]):
                continue
            day, month, year = map(int, cells[0].split("/"))
            iso_date = date(year, month, day).isoformat()
            milestones.append({"fecha": iso_date, "tramite": cells[1]})
    if not milestones:
        # SITEX has used table headers split into separate rows; still require
        # explicit date/trámite pairs rather than deriving dates from prose.
        for m in re.finditer(r"(\d{2}/\d{2}/\d{4})\s+([^\d]+?)(?=\s+\d{2}/\d{2}/\d{4}|$)", text):
            d, title = m.groups()
            day, month, year = map(int, d.split("/"))
            milestones.append({"fecha": date(year, month, day).isoformat(), "tramite": title.strip()})
    if not milestones:
        raise ValueError("SITEX page does not expose dated PGM milestones")
    latest = max(milestones, key=lambda x: x["fecha"])
    return [{
        "id": "casar-de-caceres-sitex-pgm-37115",
        "municipio": "Casar de Cáceres",
        "codigo_ine": "10049",
        "titulo": "Plan General Municipal de Casar de Cáceres",
        "tipo": "Plan General Municipal",
        "fase": "vigente",
        "fecha": latest["fecha"],
        "fecha_publicacion": next((m["fecha"] for m in milestones if "publicación en DOE de la aprobación definitiva".casefold() in m["tramite"].casefold()), None),
        "url": PLANNING_URL,
        "url_documento": "https://sitex.juntaex.es/SITEX/ptofiguras/viewrefundido/287",
        "source": "sitex_junta_extremadura",
        "origen": "registro_administrativo_instrumentos_planeamiento_urbanistico",
        "descripcion": "Instrumento vigente. Hitos y fechas según el registro SITEX.",
        "tramites": milestones,
        "publication_ready": False,
        "geometry_status": "No se verificó geometría asociada al registro.",
    }]


class CasarDeCaceresAdapter(AyuntamientoAdapter):
    """Portal adapter. Gestiona notices are read by the shared board reader."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://casardecaceres.sedelectronica.es")

    def _write(self, path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        url = str(self.config.get("planning_url") or PLANNING_URL)
        request = Request(url, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        with urlopen(request, timeout=30) as response:
            final_url = response.geturl()
            if not final_url.startswith("https://sitex.juntaex.es/SITEX/ptofiguras/"):
                raise ValueError("Unexpected redirect from official SITEX planning source")
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("SITEX planning page exceeds bounded response size")
        rows = parse_planning(body.decode("utf-8", errors="replace"))
        return {**self._write(Path(out_jsonl), rows), "source": url, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(Path(out_jsonl), []), "status": "disabled", "reason": "No reliable public granted-licence register was verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
