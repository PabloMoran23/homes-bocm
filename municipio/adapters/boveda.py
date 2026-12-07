"""Bóveda planning inventory from the official Xunta environmental register."""
from __future__ import annotations

import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urljoin

import requests

from municipio.adapters.portal import AyuntamientoAdapter


INVENTORY_URL = "https://medioambiente.xunta.gal/en-curso"
DETAIL_PARAMS = {
    "p_p_id": "aaeRunning_WAR_aae",
    "p_p_lifecycle": "0",
    "p_p_state": "normal",
    "p_p_mode": "view",
    "p_p_col_id": "column-2",
    "p_p_col_count": "1",
    "_aaeRunning_WAR_aae__spage": "/portlet_action/aae/detalleProxecto?id=490",
    "_aaeRunning_WAR_aae_id": "490",
}
DETAIL_URL = INVENTORY_URL + "?" + urlencode(DETAIL_PARAMS)
DOCUMENTS = (
    ("Documento de inicio", "2008-02-21"),
    ("Addenda ó documento de inicio", "2010-07-21"),
    ("Documento de referencia", "2010-09-10"),
)


class _TextBlocks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tag: str | None = None
        self.parts: list[str] = []
        self.blocks: list[tuple[str, str]] = []
        self.anchor_href: str | None = None
        self.anchor_parts: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.anchor_href = dict(attrs).get("href")
            self.anchor_parts = []
        if tag in {"h1", "h2", "h3", "p", "td", "th"}:
            self.tag, self.parts = tag, []

    def handle_data(self, data: str) -> None:
        if self.tag:
            self.parts.append(data)
        if self.anchor_href:
            self.anchor_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.anchor_href:
            text = " ".join("".join(self.anchor_parts).split())
            self.links.append((text, self.anchor_href))
            self.anchor_href = None
            self.anchor_parts = []
        if tag == self.tag:
            text = " ".join("".join(self.parts).split())
            if text:
                self.blocks.append((tag, text))
            self.tag = None


def parse_project_detail(page: str) -> list[dict[str, Any]]:
    """Parse the single Bóveda record and its explicitly dated source documents."""
    parser = _TextBlocks()
    parser.feed(page)
    texts = [text for _, text in parser.blocks]
    joined = "\n".join(texts)
    required = (
        "Plan xeral de ordenación muncipal do Concello de Bóveda",
        "0490/2008",
        "2010AAE0149",
        "Concello de Bóveda",
        "En curso",
    )
    if not all(value.casefold() in joined.casefold() for value in required):
        raise ValueError("Xunta detail no longer contains the verified Bóveda planning record")
    if "27/07/2010" not in joined or "26/08/2010" not in joined:
        raise ValueError("Xunta detail missing the consultation period dates")
    document_links = {}
    for label, published in DOCUMENTS:
        year, month, day = published.split("-")
        source_date = f"{day}/{month}/{year}"
        match = next(
            ((text, href) for text, href in parser.links
             if label.casefold() in text.casefold() and source_date in text),
            None,
        )
        if match is None:
            raise ValueError(f"Xunta detail missing expected document/date: {label}")
        document_links[label] = {
            "titulo": label,
            "fecha": published,
            "url": urljoin(DETAIL_URL, match[1]),
        }
    identity = "https://medioambiente.xunta.gal/aae/490"
    return [{
        "id": "boveda-proy-" + hashlib.sha256(identity.encode()).hexdigest()[:16],
        "municipio": "Bóveda",
        "codigo_ine": "27008",
        "titulo": required[0],
        "tipo": "Plan Xeral de Ordenación Municipal",
        "fase": "En curso",
        "expediente": "2010AAE0149",
        "codigo_plan": "0490/2008",
        "fecha": None,
        "fecha_publicacion": None,
        "fecha_inicio_consulta": "2010-07-27",
        "fecha_fin_consulta": "2010-08-26",
        "url": DETAIL_URL,
        "url_inventario": INVENTORY_URL,
        "source": "xunta_galicia",
        "origen": "inventario_planes_en_tramitacion",
        "descripcion": "Plan xeral de ordenación municipal promovido polo Concello de Bóveda; ficha da Xunta en estado En curso.",
        "documentos": list(document_links.values()),
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "No se publica geometría en esta ficha de evaluación ambiental.",
    }]


class BovedaAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        response = requests.get(
            DETAIL_URL,
            timeout=30,
            verify=False,
            headers={"User-Agent": self.config.get("user_agent", "homes-municipio-boveda/1.0")},
        )
        response.raise_for_status()
        rows = parse_project_detail(response.text)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows), "source": INVENTORY_URL, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se verificó un registro público municipal de licencias"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
