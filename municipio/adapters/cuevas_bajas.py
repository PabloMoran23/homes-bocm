"""Fuentes oficiales de planeamiento y publicaciones de Cuevas Bajas."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLANNING_URL = "https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/47500"
PLANNING_URLS = (
    # The DAEPu register has two published decisions for the same PGOU file.
    "https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/46063",
    PLANNING_URL,
)
_DMY = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


class _RecordParser(HTMLParser):
    """Extract labelled fields from the Junta's public resolution detail page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.label = False
        self.box = False
        self.current: list[str] = []
        self.fields: dict[str, str] = {}
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "label":
            self.label = True
            self.current = []
        if tag == "div" and "box" in (attrs_dict.get("class") or "").split():
            self.box = True
            self.current = []
        if tag == "a" and attrs_dict.get("href"):
            href = attrs_dict["href"] or ""
            if "/downloadfile/" in ("/" + href.lower()) or href.lower().endswith((".pdf", ".doc", ".docx")):
                self.links.append(href)

    def handle_data(self, data: str) -> None:
        if self.label or self.box:
            self.current.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "label" and self.label:
            self.pending_label = " ".join("".join(self.current).split()).rstrip(":")
            self.label = False
            self.current = []
        if tag == "div" and self.box:
            value = " ".join("".join(self.current).split())
            label = getattr(self, "pending_label", "")
            if label and value:
                self.fields[label] = value
            self.box = False
            self.current = []


def _iso_dmy(text: str) -> str | None:
    match = _DMY.search(text)
    if not match:
        return None
    day, month, year = (int(value) for value in match.groups())
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def parse_planning_record(document: str, source_url: str = PLANNING_URL) -> list[dict[str, Any]]:
    parsed = _RecordParser()
    parsed.feed(document)
    fields = parsed.fields
    title = fields.get("Actuación", "")
    if "CUEVAS BAJAS" not in title.upper() or "PLAN" not in title.upper():
        raise ValueError("La ficha DAEPu no identifica el planeamiento de Cuevas Bajas")
    record_id = "cuevas-bajas-daepu-" + hashlib.sha256(source_url.encode()).hexdigest()[:16]
    document_url = urljoin(source_url, parsed.links[0]) if parsed.links else None
    resolution_date = _iso_dmy(fields.get("Fecha de Resolución", ""))
    return [{
        "id": record_id,
        "municipio": "Cuevas Bajas",
        "codigo_ine": "29047",
        "titulo": title,
        "tipo": "planeamiento urbanístico",
        "fase": fields.get("Tipo de Resolución") or fields.get("Tipo") or "evaluación ambiental estratégica",
        "fecha": None,
        "fecha_publicacion": None,
        "fecha_aprob": None,
        "fecha_resolucion": resolution_date,
        "url": source_url,
        "url_documento": document_url,
        "source": "Junta de Andalucía DAEPu",
        "origen": "planeamiento_municipal",
        "expediente": fields.get("Número de Expediente"),
        "descripcion": "Registro oficial de evaluación ambiental estratégica de instrumentos de planeamiento urbanístico.",
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
    }]


class CuevasBajasAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://cuevasbajas.sedelectronica.es")

    def _planning(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        user_agent = self.config.get("user_agent", "homes-municipio-cuevas-bajas/1.0")
        for source_url in PLANNING_URLS:
            request = Request(source_url, headers={"User-Agent": user_agent})
            with urlopen(request, timeout=30) as response:
                body = response.read(2_000_001)
                if len(body) > 2_000_000:
                    raise ValueError("DAEPu detail exceeds bounded response size")
                document = body.decode(response.headers.get_content_charset() or "utf-8")
            rows.extend(parse_planning_record(document, source_url))
        return rows

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._planning()
        self._write(out_jsonl, rows)
        return {"status": "ok", "rows": len(rows), "sources": list(PLANNING_URLS), "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
