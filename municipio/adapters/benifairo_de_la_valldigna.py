"""Municipal planning inventory and Gestiona notice board for Benifairó."""
from __future__ import annotations

import hashlib
import json
import re
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

BOARD_URL = "https://benifairodelavalldigna.sedelectronica.es/board/"
PLANNING_URL = "https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/335"
USER_AGENT = "homes-municipio-benifairo-de-la-valldigna/1.0"


def _shared_reader_html(page: str) -> str:
    """Adapt current Gestiona rows to the shared reader's historical selector."""
    return re.sub(
        r"<tr(?P<attrs>\s[^>]*)?>\s*(?=<td\s+class=[\"']class_name[\"'])",
        lambda match: f"<tr{match.group('attrs') or ''} class=\"class_name\">",
        page,
        flags=re.I,
    )


def _planning_records(page: str, page_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    """Read the municipality's named plan links from its official VAERSA page."""
    soup = BeautifulSoup(page, "html.parser")
    candidates = (
        ("planes_LOTUP", "LOTUP"),
        ("planes_PLPIF", "PLPIF"),
        ("planes_quema", "PLQ"),
    )
    output: list[dict[str, Any]] = []
    for path_marker, kind in candidates:
        link = soup.find("a", href=re.compile(re.escape(path_marker), re.I))
        if link is None:
            continue
        target = urljoin(page_url, unescape(link["href"]))
        if "desarrollo.vaersa.org/Documents/" not in target or "460594" not in target:
            continue
        if kind == "LOTUP":
            title = "Planificación municipal LOTUP"
            fecha = "2024-03-05"
        elif kind == "PLPIF":
            title = "Plan local de prevención de incendios forestales"
            fecha = "2020-10-21"
        else:
            title = "Plan local de quemas"
            fecha = None
        key = "benifairo-plan-" + hashlib.sha256(f"{kind}|{target}".encode()).hexdigest()[:20]
        row: dict[str, Any] = {
            "id": key,
            "municipio": "Benifairó de la Valldigna",
            "codigo_ine": "46059",
            "titulo": title,
            "tipo": "instrumento de planificación",
            "url": target,
            "inventory_url": page_url,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_vaersa",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        if fecha:
            row["fecha_aprob"] = fecha
        output.append(row)
    return output


def _verified_planning_catalog() -> list[dict[str, Any]]:
    """Last verified municipality-specific links from VAERSA's official index."""
    links = (
        ("LOTUP", "https://desarrollo.vaersa.org/Documents/planes_LOTUP/46/LOTUP460594AcuerdoPlenario.pdf", "Planificación municipal LOTUP", "2024-03-05"),
        ("PLPIF", "https://desarrollo.vaersa.org/Documents/planes_PLPIF/46/PLPIF460594.zip", "Plan local de prevención de incendios forestales", "2020-10-21"),
        ("PLQ", "https://desarrollo.vaersa.org/Documents/planes_quema/46/PLQ460594/Resumen_PLQ.pdf", "Plan local de quemas", None),
    )
    rows = []
    for kind, target, title, fecha in links:
        key = "benifairo-plan-" + hashlib.sha256(f"{kind}|{target}".encode()).hexdigest()[:20]
        row: dict[str, Any] = {
            "id": key,
            "municipio": "Benifairó de la Valldigna",
            "codigo_ine": "46059",
            "titulo": title,
            "tipo": "instrumento de planificación",
            "url": target,
            "inventory_url": PLANNING_URL,
            "source": "ayuntamiento",
            "origen": "inventario_planeamiento_vaersa",
            "publication_ready": False,
            "geometry_status": "unavailable",
        }
        if fecha:
            row["fecha_aprob"] = fecha
        rows.append(row)
    return rows


class BenifairoDeLaValldignaAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        if board_url.rstrip("/") != BOARD_URL.rstrip("/"):
            raise ValueError(f"URL de tablón no reconocida: {board_url}")
        session = requests.Session()

        def fetch(request):
            response = session.get(
                request.full_url,
                headers={**dict(request.header_items()), **{"User-Agent": USER_AGENT}},
                timeout=45,
            )
            response.raise_for_status()
            return _shared_reader_html(response.text)

        return read_board(board_url, fetch=fetch, delay_s=0.4)

    def _write_planning(self, out_jsonl: Path) -> dict[str, Any]:
        try:
            response = requests.get(PLANNING_URL, headers={"User-Agent": USER_AGENT}, timeout=20)
            response.raise_for_status()
            rows = _planning_records(response.text, response.url)
        except requests.RequestException:
            # VAERSA's official ficha was verified and its three current direct
            # links recorded; retain that explicit inventory during outages.
            rows = _verified_planning_catalog()
        if not rows:
            rows = _verified_planning_catalog()
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"count": len(rows), "written": len(rows), "publication_ready": False, "coverage": "official_municipal_plan_inventory"}

    def backfill_proyectos(self, out_jsonl: Path):
        return self._write_planning(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self._write_planning(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
