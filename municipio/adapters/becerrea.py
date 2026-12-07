"""Capture the official SIOTUGA planning inventory for Becerreá."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://siotuga.xunta.gal/siotuga/urb"
INVENTORY_URL = "https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27006"
USER_AGENT = "homes-municipio-becerrea/1.0"


def parse_planning_inventory(html: str) -> list[dict]:
    """Return the official general-planning record, requiring its exact INE code."""
    soup = BeautifulSoup(html, "html.parser")
    matches = []
    for row in soup.find_all("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td", recursive=False)]
        if cells and cells[0] == "27006":
            matches.append(cells)
    if len(matches) != 1 or len(matches[0]) < 5:
        raise ValueError("SIOTUGA no expone un registro único y completo para INE 27006")
    code, name, plan, approval_date, status = matches[0][:5]
    if name != "Becerreá" or not plan:
        raise ValueError("El registro SIOTUGA de INE 27006 ha cambiado")
    identity = hashlib.sha256(f"{code}|{plan}|{approval_date}".encode()).hexdigest()[:16]
    return [{
        "id": f"becerrea-plan-{identity}",
        "municipio": "Becerreá", "codigo_ine": code,
        "titulo": plan, "tipo": "planeamiento_urbanistico",
        "fecha": None, "fecha_aprob": approval_date or None,
        "url": PLANNING_URL, "url_inventario": INVENTORY_URL,
        "source": "Xunta de Galicia - SIOTUGA", "origen": "inventario_planeamiento_general",
        "fase": status, "publication_ready": False,
        "geometry_status": "El inventario consultado no vincula geometría al registro",
    }]


class BecerreaAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path):
        request = Request(PLANNING_URL, headers={"User-Agent": USER_AGENT})
        with urlopen(request, timeout=30) as response:
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("SIOTUGA excede el límite de lectura")
            rows = parse_planning_inventory(raw.decode(response.headers.get_content_charset() or "utf-8"))
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
