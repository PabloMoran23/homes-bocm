"""Fontanar notice board and official regional PAU register adapter."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

PAU_URL = "https://urbanismo.castillalamancha.es/registros/pau-gu"
REGIONAL_HOST = "urbanismo.castillalamancha.es"


def _iso_dmy(value: str) -> str | None:
    match = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", value)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_pau_register(document: str, source_url: str = PAU_URL) -> list[dict[str, Any]]:
    """Return the Fontanar entries in the official Guadalajara PAU register."""
    soup = BeautifulSoup(document, "html.parser")
    rows: dict[str, dict[str, Any]] = {}
    for tr in soup.select("tr"):
        cells = tr.find_all(["td", "th"], recursive=False)
        if not cells or not any(cell.get_text(" ", strip=True).casefold() == "fontanar" for cell in cells):
            continue
        link = tr.select_one("a[href]")
        if not link:
            continue
        detail_url = urljoin(source_url, link["href"])
        if not detail_url.startswith(f"https://{REGIONAL_HOST}/registros/pau/"):
            continue
        title = link.get_text(" ", strip=True)
        if not title:
            continue
        record_date = next((_iso_dmy(cell.get_text(" ", strip=True)) for cell in cells
                            if _iso_dmy(cell.get_text(" ", strip=True))), None)
        key = "fontanar-pau-" + hashlib.sha256(detail_url.encode("utf-8")).hexdigest()[:16]
        rows.setdefault(key, {
            "id": key,
            "municipio": "Fontanar",
            "codigo_ine": "19117",
            "titulo": title,
            "tipo": "Programa de Actuación Urbanizadora (PAU)",
            "fase": None,
            "fecha": None,
            "fecha_registro": record_date,
            "url": source_url,
            "url_documento": detail_url,
            "source": "ayuntamiento",
            "origen": "registro_regional_pau",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El registro no aporta geometría vinculada al proyecto",
        })
    if not rows:
        raise ValueError("El registro oficial ya no muestra filas de PAU para Fontanar")
    return list(rows.values())


class FontanarAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture the official board and the regional urbanization-program register."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        return read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(
            PAU_URL, timeout=30,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-fontanar/1.0")},
        )
        response.raise_for_status()
        if response.url != PAU_URL or response.url.split("/", 3)[2] != REGIONAL_HOST:
            raise ValueError("Redirección inesperada del registro PAU")
        records = parse_pau_register(response.text, response.url)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text(
            "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
            encoding="utf-8",
        )
        return {"status": "ok", "rows": len(records), "source": PAU_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público municipal de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
