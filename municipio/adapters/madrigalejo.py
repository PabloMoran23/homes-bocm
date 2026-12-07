"""Madrigalejo's current planning inventory from the Junta de Extremadura SITEX."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

SITEX = "https://sitex.juntaex.es/SITEX"
REGISTER_URL = f"{SITEX}/ptofiguras/ripu"
USER_AGENT = "homes-municipio-madrigalejo/1.0"


def _iso_dmy(value: str | None) -> str | None:
    value = (value or "").strip()
    if not value:
        return None
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_register(page: str) -> list[dict[str, str]]:
    """Return all current, published Madrigalejo figures from SITEX's register."""
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one("table#registros")
    if table is None:
        raise ValueError("SITEX planning register table not found")
    rows = []
    for tr in table.select("tbody tr") or table.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in tr.find_all("td", recursive=False)]
        if len(cells) < 5 or cells[3].casefold() != "madrigalejo" or cells[4].casefold() != "vigente":
            continue
        link = tr.select_one('a[href*="ptofigura="]')
        match = re.search(r"ptofigura=(\d+)", link.get("href", "")) if link else None
        if not match:
            raise ValueError("SITEX current Madrigalejo figure lacks a detail link")
        rows.append({
            "ref": cells[0],
            "fecha_registro": _iso_dmy(cells[1]),
            "codigo": cells[2],
            "id": match.group(1),
            "url": f"{SITEX}/ptofiguras/viewsigcat/{match.group(1)}",
        })
    if not rows:
        raise ValueError("SITEX register contains no current Madrigalejo figures")
    return rows


def parse_detail(page: str) -> dict[str, Any]:
    soup = BeautifulSoup(page, "html.parser")
    values: dict[str, str] = {}
    for row in soup.select("table tr"):
        th, td = row.find("th"), row.find("td")
        if th and td:
            label = th.get_text(" ", strip=True).rstrip(":")
            value = td.get_text(" ", strip=True)
            if label and value:
                values[label] = value
    title = values.get("Figura urbanística")
    if not title:
        raise ValueError("SITEX figure detail lacks its official title")
    # Link only to documents actually exposed in the figure resource table.
    documents = []
    for anchor in soup.select("#listadorecursosplaneamiento a[href]"):
        href = urljoin(SITEX + "/", anchor["href"])
        if href.startswith(SITEX + "/") and anchor.get_text(" ", strip=True):
            documents.append({"titulo": anchor.get_text(" ", strip=True), "url": href})
    dedup = {item["url"]: item for item in documents}
    return {
        "titulo": title,
        "tipo": values.get("Tipo de tramitación"),
        "estado": values.get("Estado"),
        "fecha_aprobacion_definitiva": _iso_dmy(values.get("Fecha AD")),
        "fecha_publicacion_aprobacion": _iso_dmy(values.get("Fecha de publicación AD")),
        "boletin_publicacion": values.get("Diario de publicación AD"),
        "documentos": list(dedup.values()),
    }


class MadrigalejoAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://madrigalejo.sedelectronica.es")
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.get("user_agent", USER_AGENT)})

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = self.session.get(REGISTER_URL, timeout=40)
        response.raise_for_status()
        inventory = parse_register(response.text)
        records = []
        for item in inventory:
            detail_response = self.session.get(item["url"], timeout=40)
            detail_response.raise_for_status()
            detail = parse_detail(detail_response.text)
            record_id = "madrigalejo-sitex-" + hashlib.sha256(item["id"].encode()).hexdigest()[:16]
            records.append({
                "id": record_id,
                "municipio": "Madrigalejo",
                "codigo_ine": "10112",
                "titulo": detail["titulo"],
                "tipo": "planeamiento_urbanistico",
                "fecha_registro": item["fecha_registro"],
                "fecha_publicacion": detail["fecha_publicacion_aprobacion"],
                "fecha_aprob": detail["fecha_aprobacion_definitiva"],
                "url": item["url"],
                "source": "Junta de Extremadura SITEX",
                "origen": "registro_instrumentos_planeamiento_vigentes",
                "referencia_sitex": item["ref"],
                "codigo_sitex": item["codigo"],
                "estado": detail["estado"],
                "boletin_publicacion": detail["boletin_publicacion"],
                "documentos": detail["documentos"],
                "publication_ready": False,
                "geometry_status": "No se publica geometría de expediente en este inventario",
            })
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {"status": "ok", "rows": len(records), "source": REGISTER_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        out_jsonl = Path(out_jsonl)
        out_jsonl.parent.mkdir(parents=True, exist_ok=True)
        out_jsonl.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
