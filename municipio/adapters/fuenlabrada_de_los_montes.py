"""SITEX planning records for Fuenlabrada de los Montes."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

SITEX_RECORDS = (
    "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37059",
    "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/40282",
    "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/39997",
    "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/34902",
)
HEADERS = {"User-Agent": "homes-municipio-fuenlabrada-de-los-montes/1.0"}


def parse_sitex(html: str, url: str) -> dict:
    """Parse one official SITEX instrument page, retaining only explicit fields."""
    soup = BeautifulSoup(html, "html.parser")
    heading = soup.find("h1")
    title = heading.get_text(" ", strip=True) if heading else ""
    body = soup.get_text(" ", strip=True)
    if "Fuenlabrada de los Montes" not in body:
        raise ValueError(f"Not a Fuenlabrada de los Montes SITEX record: {url}")
    fields = {}
    for row in soup.select("tr"):
        cells = [cell.get_text(" ", strip=True) for cell in row.select("th, td")]
        if len(cells) >= 2:
            fields[cells[0].strip().rstrip("|")] = cells[1].strip()
    title = fields.get("Figura urbanística") or title
    if not title or title == "Cargando...":
        raise ValueError(f"SITEX instrument title is unavailable: {url}")
    normalized_fields = {}
    for key, value in fields.items():
        match = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", key)
        if match:
            day, month, year = match.groups()
            key = f"{year}-{month}-{day}"
        match = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", value)
        if match:
            day, month, year = match.groups()
            value = f"{year}-{month}-{day}"
        normalized_fields[key] = value
    identity = url.rstrip("/").rsplit("/", 1)[-1]
    record = {
        "id": "fuenlabrada-sitex-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
        "municipio": "Fuenlabrada de los Montes",
        "codigo_ine": "06051",
        "titulo": title,
        "tipo": "planeamiento_urbanistico",
        "url": url,
        "source": "sitex_juntaex",
        "origen": "registro_instrumentos_planeamiento",
        "publication_ready": False,
        "geometry_status": "unavailable",
    }
    record.update({"estado": fields.get("Estado")} if fields.get("Estado") else {})
    ref = fields.get("Referencia") or fields.get("Nº de depósito")
    if ref:
        record["expediente"] = ref
    # Keep official details and dates from the source page without guessing semantics.
    record["metadata_sitex"] = normalized_fields
    for link in soup.select("a[href]"):
        href = urljoin(url, link["href"])
        if href.startswith("https://") and ("/downloaddocumento/" in href or "doe.juntaex.es/" in href):
            record.setdefault("documentos", []).append({"titulo": link.get_text(" ", strip=True), "url": href})
    return record


class FuenlabradaDeLosMontesAdapter(AyuntamientoAdapter):
    def _planning(self, output: Path) -> dict:
        records = []
        for url in SITEX_RECORDS:
            response = requests.get(url, headers=HEADERS, timeout=30)
            response.raise_for_status()
            records.append(parse_sitex(response.text, response.url))
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records), encoding="utf-8")
        return {"count": len(records), "written": len(records), "publication_ready": False,
                "coverage": "municipal_records_verified_in_sitex"}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._planning(out_jsonl)

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._planning(out_jsonl)

    @staticmethod
    def _empty(path: Path) -> dict:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self._empty(out_jsonl)
