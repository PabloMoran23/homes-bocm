"""Garafía planning inventory from the official SITCAN open data catalogue."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

from municipio.adapters.portal import AyuntamientoAdapter

DATASET_API = "https://opendata.sitcan.es/api/3/action/package_show?id=planeamiento-urbanistico-de-garafia"
DATASET_PAGE = "https://opendata.sitcan.es/es/dataset/planeamiento-urbanistico-de-garafia"
ALLOWED_RESOURCE_HOSTS = {"opendata.sitcan.es", "www.idecanarias.es", "idecanarias.es", "geobdp.grafcan.es"}
_DATE = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})(?!\d)")


def _iso_dates(text: str) -> list[str]:
    result = []
    for day, month, year_text in _DATE.findall(text or ""):
        year = int(year_text)
        if len(year_text) == 2:
            year += 1900 if year >= 70 else 2000
        try:
            value = date(year, int(month), int(day)).isoformat()
        except ValueError:
            continue
        if value not in result:
            result.append(value)
    return result


def parse_dataset(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize the catalogue's multiple formats into one row per plan."""
    if payload.get("success") is not True or not isinstance(payload.get("result"), dict):
        raise ValueError("SITCAN did not return a successful dataset record")
    dataset = payload["result"]
    if dataset.get("name") != "planeamiento-urbanistico-de-garafia":
        raise ValueError("Unexpected SITCAN dataset")

    groups: dict[str, list[dict[str, Any]]] = {}
    for resource in dataset.get("resources", []):
        if not isinstance(resource, dict):
            raise ValueError("Malformed SITCAN resource")
        title = " ".join(str(resource.get("name") or "").split())
        url = str(resource.get("url") or "")
        parsed_url = urlparse(url)
        if not title or parsed_url.scheme not in {"http", "https"} or parsed_url.hostname not in ALLOWED_RESOURCE_HOSTS:
            raise ValueError("SITCAN resource has missing metadata or an unexpected URL")
        if parsed_url.scheme != "https":
            url = parsed_url._replace(scheme="https").geturl()
        groups.setdefault(title, []).append({
            "titulo": title,
            "formato": " ".join(str(resource.get("format") or "").split()),
            "descripcion": " ".join(str(resource.get("description") or "").split()),
            "url": url,
        })

    if not groups:
        raise ValueError("SITCAN dataset contains no planning records")

    records = []
    for title, resources in groups.items():
        descriptions = [item["descripcion"] for item in resources if item["descripcion"]]
        dates = _iso_dates(" ".join([title, *descriptions]))
        # Prefer the official document index (PDF), then the online plan viewer.
        preferred = next((r for r in resources if r["formato"].upper() == "PDF"), None)
        preferred = preferred or next((r for r in resources if r["formato"].upper() == "HTML"), None)
        preferred = preferred or resources[0]
        identity = hashlib.sha256(title.encode("utf-8")).hexdigest()[:20]
        records.append({
            "id": f"garafia-plan-{identity}",
            "municipio": "Garafía",
            "codigo_ine": "38016",
            "titulo": title,
            "tipo": "instrumento_planeamiento",
            "fase": "aprobación definitiva" if "aprobación definitiva" in title.lower() else None,
            "fecha": None,
            "fecha_publicacion": dates[0] if dates else None,
            "fechas_publicacion": dates,
            "url": preferred["url"],
            "source_url": DATASET_PAGE,
            "source": "Gobierno de Canarias / SITCAN",
            "origen": "registro_planeamiento_canarias",
            "descripcion": descriptions[0] if descriptions else None,
            "documentos": resources,
            "publication_ready": False,
            "geometry_status": "El registro ofrece documentación urbanística, no geometría de proyectos.",
        })
    return records


class GarafiaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.garafia.es")

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(
            DATASET_API,
            timeout=30,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-garafia/1.0")},
        )
        response.raise_for_status()
        rows = parse_dataset(response.json())
        result = self._write(out_jsonl, rows)
        return {**result, "source": DATASET_PAGE, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        # SITCAN is a small, authoritative current catalogue; refresh as a snapshot.
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No verified complete public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
