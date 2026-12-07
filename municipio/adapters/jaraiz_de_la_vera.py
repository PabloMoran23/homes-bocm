"""Jaraíz de la Vera: official SITEX planning record; notices use shared Gestiona reader."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

SITEX_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/viewrefundido/354"
USER_AGENT = "homes-municipio-jaraiz-de-la-vera/1.0"


def parse_planning(html: str, page_url: str = SITEX_URL) -> list[dict]:
    """Return the verified current municipal PGM and its official documents."""
    soup = BeautifulSoup(html, "html.parser")
    text = " ".join(soup.stripped_strings)
    if "Jaraíz de la Vera" not in text or "Refundido vigente" not in text or "PGM" not in text:
        raise ValueError("SITEX page does not identify Jaraíz's current consolidated PGM")
    documents = []
    for anchor in soup.select("a[href]"):
        href = urljoin(page_url, anchor["href"])
        title = anchor.get_text(" ", strip=True)
        if "sitex.juntaex.es" not in href or "/downloads/archivos/" not in href:
            continue
        if title and ("PDF" in title or "Hoja" in title):
            documents.append({"titulo": title, "url": href})
    if not any("Normativa refundida" in item["titulo"] for item in documents):
        raise ValueError("SITEX current PGM page lacks its consolidated planning document")
    update_match = re.search(r"Fecha de actualización\s+(\d{1,2})/(\d{1,2})/(\d{4})", text, re.I)
    updated = None
    if update_match:
        day, month, year = (int(value) for value in update_match.groups())
        try:
            updated = date(year, month, day).isoformat()
        except ValueError:
            updated = None
    unique = {item["url"]: item for item in documents}
    key = hashlib.sha256(SITEX_URL.encode("utf-8")).hexdigest()[:16]
    return [{
        "id": f"jaraiz-de-la-vera-pgm-{key}",
        "municipio": "Jaraíz de la Vera",
        "codigo_ine": "10104",
        "titulo": "Plan General Municipal refundido vigente de Jaraíz de la Vera",
        "tipo": "PGM",
        "fase": "vigente",
        "fecha": None,
        "fecha_publicacion": None,
        "fecha_actualizacion": updated,
        "url": page_url,
        "source": "Junta de Extremadura - SITEX",
        "origen": "registro_oficial_planeamiento",
        "documentos": list(unique.values()),
        "publication_ready": False,
        "geometry_status": "No se verificó geometría asociada a un proyecto de ejecución",
    }]


class JaraizDeLaVeraAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        response = requests.get(SITEX_URL, timeout=40, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
        rows = parse_planning(response.text, response.url)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SITEX_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
