"""Tiana notice board and AMB planning-inventory adapter."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import requests

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_INDEX = "https://geoportalplanejament.amb.cat/Informacio/Contingut/Llistats_expedients/Llistats_expedients_ca.htm"
PLANNING_LISTS = {
    "b": "https://geoportalplanejament.amb.cat/Informacio/Llistats_expedients/b/08282_b.pdf",
    "c": "https://geoportalplanejament.amb.cat/Informacio/Llistats_expedients/c/08282_c.pdf",
}
_START = re.compile(r"^\s*(\d{4}/\d{6})\s+(\S+)\s+(.*?)\s{2,}(V/A|N\s+G|V|G|H)\s+(.*)$")
_DATE = re.compile(r"\d{1,2}/\d{1,2}/\d{4}")


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    day, month, year = (int(part) for part in value.split("/"))
    return f"{year:04d}-{month:02d}-{day:02d}"


def parse_planning_text(text: str, source_url: str, *, source_kind: str) -> list[dict[str, Any]]:
    """Parse AMB's text-preserving planning PDF rows; omit explicitly historic files."""
    rows: dict[str, dict[str, Any]] = {}
    last_key: str | None = None
    for line in text.splitlines():
        match = _START.match(line)
        if not match:
            if last_key and line.strip() and line[:135].strip() and not line.lstrip().startswith("Data d'actualització"):
                rows[last_key]["titulo"] += " " + " ".join(line[:135].split())
            elif line.strip():
                last_key = None
            continue
        expediente, tipo, title, raw_state, tail = match.groups()
        state = re.sub(r"\s+", "", raw_state)
        if state == "H":
            last_key = None
            continue
        date_matches = list(_DATE.finditer(tail))
        dates = [item.group() for item in date_matches]
        title = " ".join(title.split())
        if not title:
            continue
        key = f"tiana-planejament-{expediente.replace('/', '-')}"
        rows[key] = {
            "id": key,
            "municipio": "Tiana",
            "codigo_ine": "08282",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fase": state,
            "fecha": _iso(dates[0]) if dates else None,
            "fecha_aprob": _iso(dates[0]) if dates else None,
            "fecha_publicacion": _iso(next(
                (item.group() for item in reversed(date_matches) if item.start() >= 20), None
            )),
            "url": source_url,
            "inventory_url": PLANNING_INDEX,
            "source": "AMB Geoportal de Planejament",
            "origen": "expedients_urbanistics_municipals",
            "expediente": expediente,
            "tipo_expediente": tipo,
            "estado_expediente": state,
            "listado": source_kind,
            "publication_ready": False,
            "geometry_status": "El inventari PDF no proporciona geometria individual",
            "lat": None,
            "lon": None,
            "geometry": None,
        }
        last_key = key
    return list(rows.values())


class TianaAyuntamientoAdapter(AyuntamientoAdapter):
    """The board uses the shared reader; planning records come from AMB PDFs."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://tiana.cat")

    @staticmethod
    def _write_empty(path: Path) -> dict[str, Any]:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        session = requests.Session()
        session.headers.update({"User-Agent": "homes-municipio-tiana/1.0"})
        combined: dict[str, dict[str, Any]] = {}
        for kind, url in PLANNING_LISTS.items():
            response = session.get(url, timeout=30)
            response.raise_for_status()
            if response.headers.get("Content-Type", "").split(";", 1)[0].lower() != "application/pdf":
                raise ValueError(f"AMB planning source is not a PDF: {url}")
            extracted = subprocess.run(
                ["pdftotext", "-layout", "-", "-"], input=response.content,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
            ).stdout.decode("utf-8", errors="replace")
            for record in parse_planning_text(extracted, url, source_kind=kind):
                combined.setdefault(record["id"], record)
        records = list(combined.values())
        if not records:
            raise ValueError("AMB Tiana planning lists contained no non-historic records")
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {
            "status": "ok", "rows": len(records), "sources": list(PLANNING_LISTS.values()),
            "coverage": "non_historic_urban_planning_inventory", "publication_ready": False,
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
