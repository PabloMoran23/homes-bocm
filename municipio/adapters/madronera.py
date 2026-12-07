"""Official Madroñera planning record from Extremadura's SITEX register."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

SITEX_RECORD = "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/39079"
SITEX_LIST = "https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=39079"
EXPECTED_TITLE = (
    "Modificación puntual nº 10 de las Normas Subsidiarias de Planeamiento "
    "Municipal, consistente en modificar los artículos 69, 71, 175, 180, 182, "
    "183 y 186, referentes a las determinaciones de uso y aprovechamiento "
    "urbanístico del suelo no urbanizable"
)


def parse_planning_record(document: str) -> dict:
    """Parse the identified SITEX detail page, requiring its official record data."""
    soup = BeautifulSoup(document, "html.parser")
    text = re.sub(r"\s+", " ", " ".join(soup.stripped_strings)).strip()
    required = ("Madroñera", "Estado", "Vigente", "Fecha AD", "Fecha de publicación AD")
    if not all(token in text for token in required) or EXPECTED_TITLE not in text:
        raise ValueError("SITEX no presenta el registro vigente de planeamiento revisado")
    if "24/09/2015" not in text or "29/06/2016" not in text:
        raise ValueError("Han cambiado las fechas explícitas del registro SITEX")

    links = []
    for anchor in soup.select("a[href]"):
        label = anchor.get_text(" ", strip=True)
        href = urljoin(SITEX_RECORD, anchor["href"])
        if label in {
            "Información pública de la aprobación inicial en DOE",
            "Publicación en DOE de la aprobación definitiva",
        }:
            links.append({"titulo": label, "url": href})
    if len(links) != 2 or any(
        urlparse(item["url"]).scheme not in {"http", "https"}
        or urlparse(item["url"]).hostname != "doe.juntaex.es"
        for item in links
    ):
        raise ValueError("SITEX ya no expone los dos documentos DOE esperados")

    record_id = hashlib.sha256(SITEX_RECORD.encode()).hexdigest()[:16]
    return {
        "id": f"madronera-proy-sitex-{record_id}",
        "municipio": "Madroñera",
        "codigo_ine": "10113",
        "titulo": EXPECTED_TITLE,
        "tipo": "modificacion_normas_subsidiarias",
        "fase": "vigente",
        "fecha": None,
        "fecha_aprob": "2015-09-24",
        "fecha_publicacion": "2016-06-29",
        "url": SITEX_RECORD,
        "url_indice": SITEX_LIST,
        "documentos": links,
        "expediente": "NNSS.R-001.M-014",
        "source": "ayuntamiento",
        "origen": "registro_planeamiento_sitex",
        "descripcion": (
            "Registro SITEX: modificación puntual nº 10 de las Normas Subsidiarias "
            "de Madroñera, estado vigente. Aprobación definitiva por CUOTEX "
            "24/09/2015; publicación de aprobación definitiva en DOE 29/06/2016."
        ),
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "El registro SITEX consultado no aporta geometría del proyecto.",
    }


class MadroneraAyuntamientoAdapter(AyuntamientoAdapter):
    def backfill_proyectos(self, out_jsonl: Path):
        response = requests.get(
            SITEX_RECORD,
            timeout=30,
            headers={"User-Agent": "homes-municipio-madronera/1.0"},
        )
        response.raise_for_status()
        if response.url != SITEX_RECORD:
            raise ValueError("Redirección inesperada en el detalle SITEX")
        row = parse_planning_record(response.text)
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        return {
            "status": "ok",
            "rows": 1,
            "source": SITEX_RECORD,
            "publication_ready": False,
            "coverage": "verified_current_planning_record",
        }

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    @staticmethod
    def _empty(out_jsonl: Path):
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No se ha verificado un registro público municipal de licencias"}

    def backfill_licencias(self, out_jsonl: Path):
        return self._empty(out_jsonl)

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self._empty(out_jsonl)
