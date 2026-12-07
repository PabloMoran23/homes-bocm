"""Alcántara notices use shared Gestiona; planning inventory comes from SITEX."""

from __future__ import annotations

import json
import re
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin
from urllib.request import Request

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.http import fetch_text

SITEX_LIST_URL = "https://sitex.juntaex.es/SITEX/ptofiguras/listadoresultadossigcat"
SITEX_DETAIL_BASE = "https://sitex.juntaex.es"


class _PlanningLinks(HTMLParser):
    """Extract source records from SITEX's municipality planning tree."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.records: list[dict[str, str]] = []
        self.current: dict[str, str] | None = None
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key: value or "" for key, value in attrs}
        if tag == "a" and attrs_dict.get("id", "").startswith("identificadordelenlaceaplaneamiento"):
            onclick = attrs_dict.get("onclick", "")
            detail = re.search(r"addTab\(['\"]([^'\"]+/viewsigcat/\d+)", onclick)
            if detail:
                self.current = {
                    "id": attrs_dict["id"].rsplit("planeamiento", 1)[-1],
                    "title": attrs_dict.get("title", ""),
                    "detail": detail.group(1),
                    "status": "",
                }
                self.text = []
        elif tag == "img" and self.current is not None:
            self.current["status"] = attrs_dict.get("title") or attrs_dict.get("alt", "")

    def handle_data(self, data: str) -> None:
        if self.current is not None:
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.current is not None:
            self.current["label"] = " ".join("".join(self.text).split())
            self.records.append(self.current)
            self.current = None
            self.text = []


def parse_planning_inventory(html: str) -> list[dict[str, Any]]:
    """Parse all SITEX tree records, retaining source status and explicit dates."""
    parser = _PlanningLinks()
    parser.feed(html)
    rows: dict[str, dict[str, Any]] = {}
    for rec in parser.records:
        title = rec["title"].strip()
        if not title:
            continue
        date_match = re.search(r"fecha publicación A\.D\.\s*:\s*(\d{2}/\d{2}/\d{4})", title, re.I)
        published = None
        if date_match:
            published = datetime.strptime(date_match.group(1), "%d/%m/%Y").date().isoformat()
        doc_id = rec["id"]
        key = f"alcantara-sitex-{doc_id}"
        rows[key] = {
            "id": key,
            "municipio": "Alcántara",
            "codigo_ine": "10008",
            "titulo": title,
            "tipo": "planeamiento_urbanistico",
            "fase": rec["status"] or None,
            "fecha": None,
            "fecha_publicacion": published,
            "url": urljoin(SITEX_DETAIL_BASE, rec["detail"]),
            "inventory_url": "https://sitex.juntaex.es/SITEX/planeamiento",
            "source": "junta_extremadura",
            "origen": "sitex_planeamiento_municipal",
            "sitex_id": doc_id,
            "codigo_instrumento": rec.get("label"),
            "descripcion": title,
            "publication_ready": False,
            "geometry_status": "No se verificó geometría asociada en este inventario.",
        }
    if not rows:
        raise ValueError("SITEX no devolvió registros municipales de planeamiento")
    return list(rows.values())


class AlcantaraAyuntamientoAdapter(AyuntamientoAdapter):
    """Municipal portal adapter selected by the registry for Alcántara."""

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        request = Request(
            SITEX_LIST_URL,
            data=b"municipioseleccionado=227",
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "X-Update": "planeamientosindex",
                "User-Agent": "homes-municipio-alcantara/1.0",
            },
        )
        html = fetch_text(request, timeout=30)
        rows = parse_planning_inventory(html)
        path = Path(out_jsonl)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": SITEX_LIST_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def _write_empty(self, path: Path) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return {"rows": 0, "status": "ok"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self._write_empty(out_jsonl)

