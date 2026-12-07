"""Fuentes oficiales de Laguna de Negrillos.

El tablón de anuncios se lee con el lector compartido Gestiona. Los proyectos
se extraen del archivo PLAU de la Junta de Castilla y León, listado municipal
de instrumentos publicados y vigentes.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter

PLAU_URL = (
    "https://servicios.jcyl.es/PlanPublica/"
    "searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=088"
)
PLAU_BASE = "https://servicios.jcyl.es"
_DMY = re.compile(r"^\d{2}/\d{2}/\d{4}$")


class _PlanTable(HTMLParser):
    """Read PLAU result rows and retain their official document links."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[dict[str, str]] = []
        self.row: dict[str, str] | None = None
        self.cell: list[str] | None = None
        self.cells: list[str] = []
        self.href = ""
        self.link_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "tr":
            self.row = {"_links": ""}
            self.cells = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []
        elif tag == "a":
            self.href = attrs_dict.get("href") or ""
            self.link_text = []

    def handle_data(self, data: str) -> None:
        if self.cell is not None:
            self.cell.append(data)
        if self.href:
            self.link_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.href and self.row is not None:
            text = " ".join("".join(self.link_text).split())
            if text == "#listado":
                self.row["index_url"] = self.href
            elif self.href.startswith("/PlanPublica/ldoc_files.do"):
                self.row["document_url"] = self.href
            self.href = ""
            self.link_text = []
        elif tag in ("td", "th") and self.cell is not None and self.row is not None:
            value = " ".join("".join(self.cell).split())
            # PLAU's result table columns: publication, agreement, title,
            # section, instrument and document index/download links.
            self.cells.append(value)
            self.cell = None
        elif tag == "tr" and self.row is not None:
            dates = [i for i, value in enumerate(self.cells) if _DMY.fullmatch(value)]
            title = next((value for value in self.cells[dates[-1] + 1:] if value), "") if dates else ""
            if len(dates) >= 2 and title:
                self.row.update({
                    "fecha_publicacion": self.cells[dates[0]],
                    "fecha_acuerdo": self.cells[dates[1]],
                    "titulo": title,
                    "figura": self.cells[0] if self.cells else "",
                    "instrumento": self.cells[1] if len(self.cells) > 1 else "",
                })
                self.rows.append(self.row)
            self.row = None


def parse_plau(html: str) -> list[dict[str, Any]]:
    parser = _PlanTable()
    parser.feed(html)
    records: list[dict[str, Any]] = []
    for row in parser.rows:
        pub, agreement = row["fecha_publicacion"], row["fecha_acuerdo"]
        try:
            pub_iso = date(int(pub[6:]), int(pub[3:5]), int(pub[:2])).isoformat() if _DMY.fullmatch(pub) else None
        except ValueError:
            pub_iso = None
        try:
            agreement_iso = date(int(agreement[6:]), int(agreement[3:5]), int(agreement[:2])).isoformat() if _DMY.fullmatch(agreement) else None
        except ValueError:
            agreement_iso = None
        doc_url = row.get("document_url")
        if doc_url:
            doc_url = re.sub(r";jsessionid=[^?]+", "", doc_url)
            doc_url = PLAU_BASE + doc_url
        records.append({
            "id": "laguna-negrillos-plan-" + hashlib.sha256(
                ("24088|" + row["titulo"] + "|" + pub).encode()
            ).hexdigest()[:18],
            "municipio": "Laguna de Negrillos",
            "codigo_ine": "24088",
            "titulo": row["titulo"],
            "tipo": row["instrumento"] or row["figura"],
            "fase": "vigente",
            "fecha": pub_iso,
            "fecha_publicacion": pub_iso,
            "fecha_acuerdo": agreement_iso,
            "url": PLAU_URL,
            "url_documento": doc_url,
            "source": "ayuntamiento",
            "origen": "plau_junta_castilla_y_leon",
            "descripcion": f"{row['figura']} · {row['instrumento']}",
            "lat": None,
            "lon": None,
            "geometry": None,
            "publication_ready": False,
            "geometry_status": "El archivo de planeamiento no proporciona geometría en esta ficha",
        })
    return records


class LagunaDeNegrillosAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://www.aytolagunadenegrillos.es")

    def _projects(self) -> list[dict[str, Any]]:
        request = Request(PLAU_URL, headers={"User-Agent": self.config.get("user_agent", "homes-municipio-laguna-de-negrillos/1.0")})
        with urlopen(request, timeout=30) as response:
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise ValueError("PLAU response exceeds bounded response size")
            records = parse_plau(raw.decode(response.headers.get_content_charset() or "utf-8"))
        if not records:
            raise ValueError("PLAU no longer exposes planning records for Laguna de Negrillos")
        return records

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        rows = self._projects()
        self._write(out_jsonl, rows)
        return {"status": "ok", "rows": len(rows), "source": PLAU_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        self._write(out_jsonl, [])
        return {"status": "disabled", "rows": 0, "reason": "No separate public feed of granted works licences was verified"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
