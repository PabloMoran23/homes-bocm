"""Planeamiento general municipal publicado por el sistema oficial SIOTUGA."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://siotuga.xunta.gal/siotuga/urb"
INE_CODE = "32052"


def parse_planning_inventory(page: str) -> list[dict]:
    """Extract the municipality's published planning row from SIOTUGA."""
    soup = BeautifulSoup(page, "html.parser")
    matching = []
    for row in soup.find_all("tr"):
        cells = [" ".join(cell.get_text(" ", strip=True).split()) for cell in row.find_all("td")]
        if cells and cells[0] == INE_CODE:
            if len(cells) < 5 or cells[1] != "Nogueira de Ramuín":
                raise ValueError("SIOTUGA row for INE 32052 changed unexpectedly")
            matching.append(cells)
    if len(matching) != 1:
        raise ValueError(f"Expected one SIOTUGA row for INE 32052; found {len(matching)}")
    _, name, plan_type, date, status = matching[0][:5]
    if not name or not plan_type:
        raise ValueError("SIOTUGA planning row lacks its name or type")
    record_url = f"{PLANNING_URL}#codigo-ine-{INE_CODE}"
    return [{
        "id": "nogueira-de-ramuin-plan-" + hashlib.sha256(record_url.encode()).hexdigest()[:16],
        "municipio": name,
        "codigo_ine": INE_CODE,
        "provincia": "Ourense",
        "titulo": f"{plan_type} de {name}",
        "tipo": plan_type,
        "fase": status or None,
        "fecha": None,
        "fecha_aprob": date or None,
        "url": PLANNING_URL,
        "source": "ayuntamiento",
        "origen": "inventario_planeamiento_siotuga",
        "descripcion": f"SIOTUGA identifica {plan_type}; estado: {status}.",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "SIOTUGA row has no project geometry",
    }]


class NogueiraDeRamuinAyuntamientoAdapter(AyuntamientoAdapter):
    def _planning_records(self) -> list[dict]:
        request = Request(PLANNING_URL, headers={"User-Agent": "homes-municipio-nogueira-de-ramuin/1.0"})
        with urlopen(request, timeout=30) as response:
            content = response.read(2_000_001)
            if len(content) > 2_000_000:
                raise ValueError("SIOTUGA response exceeds 2 MB")
            page = content.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
        return parse_planning_inventory(page)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        records = self._planning_records()
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {"status": "ok", "rows": len(records), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
