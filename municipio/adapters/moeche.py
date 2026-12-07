"""Moeche municipal planning inventory; notices use the shared Gestiona reader."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://siotuga.xunta.gal/siotuga/urb?lang=es_ES"
DOCUMENTATION_URL = "https://moeche.gal/pxom/"
USER_AGENT = "homes-municipio-moeche/1.0"


def parse_planning_inventory(html: str) -> list[dict[str, Any]]:
    """Return the one SIOTUGA plan row for INE 15049, rejecting missing/ambiguous data."""
    soup = BeautifulSoup(html, "html.parser")
    found = []
    for row in soup.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.select("th, td")]
        if cells and cells[0] == "15049":
            found.append(cells)
    if len(found) != 1 or len(found[0]) < 5:
        raise ValueError("SIOTUGA no expone una fila única y completa para Moeche (15049)")
    ine, name, figure, approved, status = found[0][:5]
    if name.casefold() != "moeche" or not figure or not status:
        raise ValueError("La fila SIOTUGA de Moeche ha cambiado o está incompleta")
    try:
        approved_date = date.fromisoformat(approved).isoformat()
    except ValueError as exc:
        raise ValueError("SIOTUGA no proporciona una fecha de aprobación válida para Moeche") from exc
    return [{
        "id": "moeche-plan-siotu-15049",
        "municipio": "Moeche",
        "codigo_ine": ine,
        "titulo": f"{figure} de Moeche",
        "tipo": figure,
        "fase": status,
        "fecha_aprob": approved_date,
        "url": PLANNING_URL,
        "url_documentacion": DOCUMENTATION_URL,
        "source": "Xunta de Galicia / SIOTUGA",
        "origen": "inventario_planeamiento_general",
        "publication_ready": False,
        "geometry_status": "El inventario acredita el instrumento, no geometría de actuaciones individuales",
    }]


class MoecheAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://moeche.sedelectronica.gal")

    def _planning_rows(self) -> list[dict[str, Any]]:
        response = requests.get(
            PLANNING_URL,
            timeout=30,
            headers={"User-Agent": self.config.get("user_agent", USER_AGENT)},
        )
        response.raise_for_status()
        if response.url.split("?", 1)[0] != PLANNING_URL.split("?", 1)[0]:
            raise ValueError("SIOTUGA redirigió fuera del inventario oficial")
        return parse_planning_inventory(response.text)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": PLANNING_URL, "publication_ready": False}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, self._planning_rows())

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(Path(out_jsonl), [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
