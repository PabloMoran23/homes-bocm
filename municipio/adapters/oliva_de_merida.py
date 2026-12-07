"""Oliva de Mérida planning feed from the Junta de Extremadura SITEX registry."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

REGISTRY_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/ripu"
DETAIL_ROOT = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/"
SITEX_HOST = "sitex.juntaex.es"
USER_AGENT = "homes-municipio-oliva-de-merida/1.0"
_DATE = re.compile(r"^\d{2}/\d{2}/\d{4}$")


def _date(value: str | None) -> str | None:
    value = (value or "").strip()
    if not _DATE.fullmatch(value):
        return None
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def parse_registry(html: str, url: str = REGISTRY_URL) -> list[dict[str, Any]]:
    """Extract every Oliva de Mérida instrument exposed in the SITEX register."""
    if urlparse(url).hostname != SITEX_HOST:
        raise ValueError("Unexpected SITEX registry host")
    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one("table#registros")
    if table is None:
        raise ValueError("SITEX registry table is missing or changed")
    if soup.select_one("#registros_paginate, .dataTables_paginate, a[rel='next']"):
        raise ValueError("SITEX registry now exposes pagination; extend the reader before accepting a partial capture")
    records: dict[str, dict[str, Any]] = {}
    for row in table.select("tr[id^='figura_']"):
        cells = [cell.get_text(" ", strip=True) for cell in row.select("td")]
        if len(cells) < 5 or cells[3].casefold() != "oliva de mérida":
            continue
        detail = row.select_one("a[href]")
        match = re.fullmatch(r"figura_(\d+)", row.get("id", ""))
        if not detail or not match:
            raise ValueError("SITEX row for Oliva de Mérida lacks a stable instrument link")
        # SITEX exposes an informational map link in the registry row; the
        # stable instrument detail view uses the same ID under viewsigcat.
        detail_url = urljoin(url, f"/SITEX/ptofiguras/viewsigcat/{match.group(1)}")
        if urlparse(detail_url).hostname != SITEX_HOST:
            raise ValueError("Unexpected SITEX detail host")
        try:
            registry_date = _date(cells[1])
        except IndexError:
            registry_date = None
        if not registry_date:
            raise ValueError(f"Invalid SITEX registry date for {match.group(1)}")
        instrument_id = match.group(1)
        records[instrument_id] = {
            "instrumento_id": instrument_id,
            "registro": cells[0],
            "fecha_deposito": registry_date,
            "referencia": cells[2],
            "estado": cells[4],
            "detail_url": detail_url,
        }
    if not records:
        raise ValueError("SITEX registry returned no Oliva de Mérida instruments")
    return list(records.values())


def parse_detail(html: str, listing: dict[str, Any]) -> dict[str, Any]:
    """Parse one SITEX instrument page while retaining explicit source dates/docs."""
    soup = BeautifulSoup(html, "html.parser")
    general: dict[str, str] = {}
    extra: dict[str, str] = {}
    procedures: list[dict[str, str | None]] = []
    for table in soup.select("table"):
        rows = table.select("tr")
        title = " ".join(rows[0].stripped_strings).upper() if rows else ""
        if "INFORMACIÓN GENERAL" in title:
            for row in rows[1:]:
                cells = [cell.get_text(" ", strip=True) for cell in row.select("th,td")]
                if len(cells) >= 2:
                    general[cells[0]] = cells[1]
        elif "MÁS INFORMACIÓN" in title:
            for row in rows[1:]:
                cells = [cell.get_text(" ", strip=True) for cell in row.select("th,td")]
                if len(cells) >= 2:
                    extra[cells[0]] = cells[1]
        elif "TRÁMITES" in title:
            for row in rows[2:]:
                cells = row.select("th,td")
                if len(cells) < 2:
                    continue
                label = cells[1].get_text(" ", strip=True)
                doc_links = []
                for anchor in cells[1].select("a[href]"):
                    href = urljoin(listing["detail_url"], anchor["href"])
                    if urlparse(href).scheme in {"http", "https"}:
                        doc_links.append({"titulo": anchor.get_text(" ", strip=True) or label, "url": href})
                procedures.append({
                    "fecha": _date(cells[0].get_text(" ", strip=True)),
                    "procedimiento": label,
                    "documentos": doc_links,
                })

    plan_title = general.get("Figura urbanística")
    territorial = general.get("Ámbito territorial", "")
    if not plan_title or "oliva de mérida" not in territorial.casefold():
        raise ValueError(f"SITEX detail page is not the expected instrument {listing['instrumento_id']}")
    documents: dict[str, dict[str, str]] = {}
    for proc in procedures:
        for doc in proc["documentos"] or []:
            documents.setdefault(doc["url"], doc)
    instrument_id = listing["instrumento_id"]
    result: dict[str, Any] = {
        "id": f"oliva-de-merida-sitex-{instrument_id}",
        "municipio": "Oliva de Mérida",
        "codigo_ine": "06094",
        "provincia": "Badajoz",
        "titulo": plan_title,
        "tipo": plan_title.split(" ", 1)[0],
        "fase": general.get("Estado") or listing["estado"],
        "fecha": None,
        "fecha_aprob": _date(extra.get("Fecha AD")),
        "fecha_publicacion": _date(extra.get("Fecha de publicación AD")),
        "fecha_deposito": listing["fecha_deposito"],
        "url": listing["detail_url"],
        "url_documento": listing["detail_url"],
        "source": "Junta de Extremadura - SITEX",
        "origen": "registro_instrumentos_planeamiento",
        "instrumento_id": instrument_id,
        "registro": listing["registro"],
        "referencia": extra.get("Referencia") or listing["referencia"],
        "estado": general.get("Estado") or listing["estado"],
        "descripcion": "\n".join(
            f"{item['fecha'] or ''} {item['procedimiento']}".strip() for item in procedures
        ),
        "procedimientos": procedures,
        "documentos": list(documents.values()),
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "SITEX feed has no verified project geometry",
    }
    if result["fecha_publicacion"] is None:
        publication = next((p["fecha"] for p in procedures if p["fecha"] and "publicación" in p["procedimiento"].casefold() and "definitiva" in p["procedimiento"].casefold()), None)
        result["fecha_publicacion"] = publication
    return result


class OlivaDeMeridaAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://olivademerida.sedelectronica.es")

    @staticmethod
    def _fetch(url: str) -> str:
        response = requests.get(url, timeout=40, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        if urlparse(response.url).hostname != SITEX_HOST:
            raise ValueError("Unexpected redirect while reading SITEX")
        return response.text

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = []
        listing = parse_registry(self._fetch(REGISTRY_URL))
        for item in listing:
            rows.append(parse_detail(self._fetch(item["detail_url"]), item))
        self._write(out_jsonl, rows)
        return {
            "status": "ok", "rows": len(rows), "source": REGISTRY_URL,
            "coverage": "all_registry_instruments_for_municipality", "publication_ready": False,
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
